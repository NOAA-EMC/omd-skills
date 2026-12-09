# Pattern: Register Pressure & Kernel Fusion/Splitting

**Scope**: `[Kokkos Portable]` — Applies to CUDA, HIP, SYCL, OpenMP, and Serial backends.

## When to apply

This pattern handles two complementary extremes:

- **Case A — Kernel Too Fat (Split / Trim / LaunchBounds)**:
  - `ncu` `LaunchStats` reports `>64–96` registers/thread, non-zero local memory spills (`lmem` / `local_load`/`local_store`), or `Block Limit Registers` capping occupancy below ~25–33%.
  - Source shows a monolithic `KOKKOS_LAMBDA` (often ported from a 500-line Fortran physics routine) capturing >15–20 `Kokkos::View` objects or declaring large per-thread local arrays (`double work[64]`).
- **Case B — Kernels Too Thin (Fuse)**:
  - `nsys` shows multiple back-to-back memory-bound elementwise `parallel_for` kernels reading and writing the same global `View` arrays, with low register counts (`<32` regs/thread) and minimal arithmetic intensity.

## Why this is slow

- **Register Spilling (Case A)**: Every captured `Kokkos::View` adds pointer + dimension metadata into the kernel parameter/register budget, and private arrays indexed dynamically spill straight to off-chip local memory (L1/L2/HBM). High register usage also caps active warps per SM, preventing the GPU from hiding memory latency.
- **Unfused Memory Round-Trips (Case B)**: Launching 4 separate pointwise kernels over the same 3D grid reads and writes the grid 4 times across HBM and pays 4× launch overhead, when 1 fused kernel performs all 4 updates in registers in a single pass.

## The fix

### Case A: Reduce Register Pressure

1. **Pack related Views or trim captures**: Do not capture entire structs containing unused `View`s by value into `KOKKOS_LAMBDA`; extract only the needed `View` handles as local variables before the lambda.
2. **Split independent stages**: Break a monolithic physics kernel into 2–3 cohesive kernels separated by natural physical boundaries (e.g., thermodynamics -> sedimentation -> flux update).
3. **Move thread-private arrays to `TeamPolicy` scratch** (`patterns/kokkos-scratch-tiling.md`) instead of dynamic stack arrays `double buf[N]`.
4. **Apply portable `Kokkos::LaunchBounds`** when a kernel is just over an occupancy cliff (e.g., 68 regs/thread -> 64 regs/thread) without causing spills:

```cpp
// Portable LaunchBounds<MaxThreadsPerBlock, MinBlocksPerSM>
// Lowers to __launch_bounds__ on CUDA/HIP; safely ignored on CPU backends.
using BoundedPolicy = Kokkos::RangePolicy<Kokkos::LaunchBounds<256, 2>>;

Kokkos::parallel_for("microphys_bounded", BoundedPolicy(0, n),
  KOKKOS_LAMBDA(const int i) {
    // ... kernel body ...
  });
```

### Case B: Fuse Memory-Bound Elementwise Loops

```cpp
// BEFORE: Two HBM passes over tmp(i)
Kokkos::parallel_for("stage1", n, KOKKOS_LAMBDA(int i) { tmp(i) = a(i) + b(i); });
Kokkos::parallel_for("stage2", n, KOKKOS_LAMBDA(int i) { out(i) = tmp(i) * c(i); });

// AFTER: Single HBM pass, tmp kept in a register (eliminates tmp allocation)
Kokkos::parallel_for("stage12_fused", n, KOKKOS_LAMBDA(int i) {
  const double t = a(i) + b(i);
  out(i) = t * c(i);
});
```

> **IEEE 754 Note**: Fusing `a * b` and `+ c` can allow FMA contraction if `-ffp-contract=off` / `--fmad=false` is missing. Keep strict IEEE 754 flags active during verification (`library/fp-repro-checks.md`).

## Verification

- **Case A (`ncu`)**: Re-run `ncu --section LaunchStats --section MemoryWorkloadAnalysis` and verify registers/thread drop, **local memory spills drop to 0**, and achieved occupancy rises alongside shorter kernel runtime. (Caution: lowering registers via `LaunchBounds` that *causes* local memory spills often makes the kernel slower—always verify total kernel time!)
- **Case B (`nsys` / `ncu`)**: Confirm fewer kernel launches, lower total DRAM bytes transferred, and shorter end-to-end wall time on both GPU and CPU `OpenMP`.
- **Numerical**: Verify `0 ULP` (strict IEEE 754 flags) per `library/fp-repro-checks.md`.

## Presenting this to the user

Show:
1. Whether the kernel was **register-limited** (Case A) or **bandwidth/launch-limited** (Case B).
2. Before/after registers/thread, local memory spill bytes, achieved occupancy, and DRAM bytes.
3. End-to-end GPU and CPU timing + IEEE 754 verification status.
