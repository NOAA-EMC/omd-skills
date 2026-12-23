# Pattern: False Sharing (Cache-Line Contention)

**Scope**: `[Both]` — OpenMP host threads and OpenACC/OpenMP-target CPU fallback threads.

## When to apply

- **CPU profiling signals (`perf c2c`)**: `perf c2c report` shows high Local HITM or Remote HITM (Hit Modified) counts on adjacent offsets within the same 64-byte cache line accessed by different threads.
- **Scaling signal**: Multithreaded runtime scales poorly or *slows down* as thread count increases from 1 -> 8 -> 32 cores despite independent per-thread work.
- **Source code signals**:
  - Per-thread accumulator/stat arrays indexed by `omp_get_thread_num()`: `real(dp) :: partial(nthreads)`, `type(stats) :: per_thread(nthreads)` with no padding (Fortran arrays are dense - 8 FP64 partials share one 64-byte line).
  - Adjacent components of a shared derived type written concurrently by different threads.
  - Thread-private histograms in a module array updated from `!$omp parallel` regions.

## Why this is slow

CPU caches move coherence ownership in **64-byte cache lines**. When Thread 0 writes `partial(1)` and Thread 1 writes `partial(2)`, both cores repeatedly invalidate each other's cache line across the interconnect (MESI/MOESI RFO ping-pong), turning a 1-cycle L1 write into a 40-150+ cycle cross-core or cross-NUMA stall. The threads share no *data* - only a cache line - hence "false" sharing.

## The fix

Prefer once-per-thread stack locals combined at region end (no shared array at all); when a persistent per-thread array is required, pad each slot to a full cache line:

```fortran
! BEFORE: 8 adjacent FP64 partials share ONE 64-byte cache line
real(real64) :: partial(nthreads)
!$omp parallel private(local_sum)
  local_sum = 0.0_real64
  !$omp do reduction(+:local_sum)   ! better: no shared array in the loop at all
  ...
  partial(omp_get_thread_num()+1) = local_sum
!$omp end parallel

! AFTER (persistent table needed): pad each slot to >= 64 bytes
type :: padded_stat
  real(real64) :: value = 0.0_real64
  real(real64) :: pad(7) = 0.0_real64   ! 8*8 = 64-byte slot (FP64x8)
end type padded_stat
type(padded_stat) :: table(nthreads)
! Inside region: table(tid+1)%value accumulates thread-locally;
! the master thread reduces table(:)%value once after the region.
```

*(Even better: keep the partial in a stack-local scalar inside the parallel region and write it once at the end - or use a `reduction` clause and delete the array. Padding is the fallback for persistent per-thread state that must survive regions.)*

## Verification

- **Profiling (`perf c2c`)**: Re-run `perf c2c record -- ./exe && perf c2c report --stdio` and confirm HITM events on the target symbol drop to near zero.
- **Scaling test**: Measure strong scaling across 1, 4, 8, 16+ OpenMP threads to confirm linear speedup restoration.
- **Numerical (B4B-preserving)**: Assert **`0 ULP`** exact match against the unpadded baseline (`library/fp-repro-checks.md`); for reduction clauses see the FP note there.

## Presenting this to the user

Show:
1. The colliding array/type and byte offsets that shared a 64-byte cache line.
2. Before/after `perf c2c` HITM counts and multi-thread scaling table.
3. Confirmation of `0 ULP` exact numerical equivalence.
