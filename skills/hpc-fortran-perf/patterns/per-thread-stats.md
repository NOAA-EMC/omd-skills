# Pattern: Per-Thread Counters (Eliminating Global Atomics and Critical Sections)

**Scope**: `[Both]` — OpenMP host regions and OpenACC/OpenMP-target kernels (device atomics serialize identically).

## When to apply

- **CPU profiling signals (`perf annotate`)**: Heavy sample concentration on locked instructions or an `!$omp critical` block incrementing a shared counter, QC rejection tally, or histogram bin from every thread.
- **GPU profiling signals (`ncu`)**: High atomic-serialization stalls on `atomicAdd`-equivalent updates (`!$acc atomic` / `!$omp atomic`) targeting a single scalar or small histogram.
- **Source code signals**: A global/module counter (`n_rejected = n_rejected + 1`, convergence tallies, diagnostic sums) updated inside every iteration of a parallel loop under `!$omp atomic` or `!$omp critical`.

## Why this is slow

Every atomic write to a single shared address serializes all participating threads (CPU cores bounce exclusive cache-line ownership; GPU threads serialize at the atomic unit). An `!$omp critical` section is worse: it serializes the *whole protected body*, not just the update. For high-frequency counters (QC filter rejection counts, microphysics convergence tallies), the synchronization can dominate the entire kernel.

## The fix

Accumulate into a private scalar inside the parallel region and combine once at the end - via a `reduction` clause where the operation allows it:

```fortran
! BEFORE: every thread hits one global atomic/critical counter
!$omp parallel do
do i = 1, n
  if (q(i) < 0.0_real64) then
    q(i) = 0.0_real64
    !$omp atomic
    n_clipped = n_clipped + 1        ! global contention per element!
  end if
end do
!$omp end parallel do

! AFTER: private accumulation, one combine at region end (integer: exact)
!$omp parallel do reduction(+:n_clipped)
do i = 1, n
  if (q(i) < 0.0_real64) then
    q(i) = 0.0_real64
    n_clipped = n_clipped + 1        ! thread-private copy only
  end if
end do
!$omp end parallel do
```

Notes:

- **Integer counters** combine exactly under any tree - safe. **Floating-point diagnostic sums** under `reduction(+:)` reassociate: document and verify per `library/fp-repro-checks.md`.
- **Histograms**: use per-thread private histogram arrays combined once after the region (mind `patterns/false-sharing.md` padding when the table persists across regions).
- **GPU kernels**: the same shape applies - `!$acc loop reduction(+:n)` or a two-pass count; never per-element device atomics to global memory in hot loops.

## Verification

- **Numerical / Logic**: Integer counts must match **exact (`0` diff)**; floating-point reductions must pass `library/fp-repro-checks.md`.
- **Profiling**: Confirm locked-instruction / critical-section samples disappear (`perf annotate`) or device atomic stalls drop (`ncu`), and multi-thread scaling improves.

## Presenting this to the user

Report:
1. The contended atomic/critical counter or histogram identified.
2. Replacement strategy (private accumulation + `reduction`, or per-thread table + final combine).
3. Before/after scaling and exact-count / ULP verification.
