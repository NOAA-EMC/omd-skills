# Pattern: False Sharing (Cache-Line Contention)

**Scope**: `[Both]` — Applies to `OpenMP`, `Kokkos::OpenMP`, and C++ `std::thread` host workloads.

## When to apply

- **CPU profiling signals (`perf c2c`)**: `perf c2c report` shows high Local HITM or Remote HITM (Hit Modified) counts on adjacent offsets within the same 64-byte cache line accessed by different threads.
- **Scaling signal**: Multithreaded CPU runtime scales poorly or *slows down* as thread count increases from 1 -> 8 -> 32 cores despite independent per-thread work.
- **Source code signals**:
  - Array of per-thread accumulators, state structs, or flags indexed by `omp_get_thread_num()` / `tid` (`double partial[nthreads];`, `struct WorkerState state[nthreads];`) without 64-byte alignment/padding.
  - Adjacent fields inside a shared struct written concurrently by different threads.

## Why this is slow

CPU caches move coherence ownership in **64-byte cache lines** (128 bytes on some spatial prefetcher pairs). When Thread 0 writes `partial[0]` and Thread 1 writes `partial[1]`, both cores repeatedly invalidate each other's cache line across the interconnect (MESI/MOESI RFO ping-pong), turning a 1-cycle L1 write into a 40–150+ cycle cross-core or cross-NUMA stall.

## The fix

Align each per-thread slot to a 64-byte cache-line boundary using `alignas(64)`:

```cpp
#include <cstddef>
#include <vector>

// BEFORE: 8 adjacent doubles share ONE 64-byte cache line -> severe false sharing
std::vector<double> thread_sums(num_threads, 0.0);

// AFTER: Each thread owns an exclusive 64-byte cache line
struct alignas(64) PaddedDouble {
  double value = 0.0;
};
static_assert(sizeof(PaddedDouble) >= 64, "Must occupy a full cache line");

std::vector<PaddedDouble> thread_sums(num_threads);
// Inside parallel region: thread_sums[tid].value += local_val;
```

*(Even better: accumulate into a stack-local register variable `double local = 0.0;` inside the thread loop and write to `thread_sums[tid].value` **once** at the end, or use `Kokkos::parallel_reduce`.)*

## Verification

- **Profiling (`perf c2c`)**: Re-run `perf c2c record -- ./exe && perf c2c report --stdio` and confirm HITM events on the target symbol/struct drop to near zero.
- **Scaling test**: Measure strong scaling across 1, 4, 8, 16+ OpenMP threads to confirm linear speedup restoration.
- **Numerical (B4B-preserving)**: Assert **`0 ULP`** exact match against unpadded baseline (`library/fp-repro-checks.md`).

## Presenting this to the user

Show:
1. The colliding struct/array and byte offsets that shared a 64-byte cache line.
2. Before/after `perf c2c` HITM counts and multi-thread scaling table.
3. Confirmation of `0 ULP` exact numerical equivalence.
