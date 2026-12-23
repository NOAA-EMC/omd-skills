# Pattern: Per-Thread / Per-Team Counters (Eliminating Global Atomics)

**Scope**: `[Both]` — Applies to Host C++ (`std::atomic`), `OpenMP` (`#pragma omp atomic`), and Kokkos (`Kokkos::atomic_add`).

## When to apply

- **CPU profiling signals (`perf annotate`)**: Heavy sample concentration on `lock xadd`, `lock cmpxchg`, or `std::atomic::fetch_add` updating a shared counter, QC rejection tally, or histogram bin.
- **GPU profiling signals (`ncu`)**: High `L2` atomic serialization stalls on `Kokkos::atomic_add` targeting a single scalar or small global histogram.
- **Source code signals**: A global atomic counter (`n_rejected++`, `n_converged++`, `diag_sum`) is incremented inside every iteration of a parallel loop.

## Why this is slow

Every atomic write to a single shared address serializes all participating threads (CPU cores bounce exclusive cache-line ownership; GPU warps serialize at the L2 atomic unit). For high-frequency counters (e.g., JEDI UFO QC filter rejection counts or microphysics convergence tallies), the atomic update can dominate the entire kernel.

## The fix

### Path A: Portable Kokkos (Use `parallel_reduce` or Team-Local Accumulation)

```cpp
// BEFORE: Every thread hits one global atomic counter
Kokkos::View<int> n_clipped("n_clipped");
Kokkos::parallel_for("clip", n, KOKKOS_LAMBDA(const int i) {
  if (q(i) < 0.0) {
    q(i) = 0.0;
    Kokkos::atomic_inc(&n_clipped()); // Global contention!
  }
});

// AFTER: Zero global atomics via Kokkos::parallel_reduce
int n_clipped = 0;
Kokkos::parallel_reduce("clip", n, KOKKOS_LAMBDA(const int i, int& local_count) {
  if (q(i) < 0.0) {
    q(i) = 0.0;
    local_count += 1;
  }
}, n_clipped);
```

### Path B: Host-Only C++ / OpenMP (Thread-Local Counter + Final Reduce)

Accumulate into a stack-local or `alignas(64)` per-thread counter (`patterns/false-sharing.md`) and sum once when the parallel region completes (or use `#pragma omp parallel for reduction(+:n_clipped)`).

## Verification

- **Numerical / Logic**: Integer counts must match **exact (`0` diff)**; floating-point reductions must pass `library/fp-repro-checks.md`.
- **Profiling**: Confirm `lock xadd` (CPU `perf annotate`) or L2 atomic stalls (GPU `ncu`) disappear and multi-thread/GPU scaling improves.

## Presenting this to the user

Report:
1. The contended atomic counter/histogram identified.
2. Replacement strategy (`Kokkos::parallel_reduce` or thread-local padded accumulation).
3. Before/after scaling and exact count / ULP verification.
