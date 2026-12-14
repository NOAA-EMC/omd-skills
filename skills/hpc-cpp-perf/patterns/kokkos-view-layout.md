# Pattern: View Layout & Memory Coalescing

**Scope**: `[Kokkos Portable]` — Applies to CUDA, HIP, SYCL, OpenMP, and Serial backends.

## When to apply

- **GPU profiling signals (`ncu`)**: `MemoryWorkloadAnalysis` shows low global load/store coalescing efficiency (`>4` 32-byte sectors per request for FP64 or `>2` for FP32), high L1TEX wavefront stall on uncoalesced accesses, or achieved DRAM throughput far below roofline.
- **CPU profiling signals (`perf`)**: High `L1-dcache-load-misses` / `LLC-load-misses` and poor auto-vectorization on multi-dimensional `Kokkos::View` loops.
- **Source code signals**:
  - `MDRangePolicy<Rank<3, Iterate::Right, Iterate::Right>>` iterating over a `LayoutLeft` View (especially in Fortran `iso_c_binding` ports where Fortran arrays are column-major!).
  - Innermost `for` or `ThreadVectorRange` loop varies a non-unit-stride dimension (`view(k, j, i)` where `i` is outer and `k` is inner on `LayoutLeft`).
  - Strided `Kokkos::subview` passed into a hot kernel without checking contiguity.

## Why this is slow

On GPUs, 32 (NVIDIA) or 64 (AMD) threads in a warp/wavefront issue memory transactions in lockstep. When adjacent threads access stride-$N$ elements instead of stride-1 elements, each thread pulls a separate 32-byte sector—wasting up to 87.5% of memory bandwidth. On CPUs, strided traversal defeats hardware prefetchers, wastes 64-byte cache lines, and forces gather instructions instead of contiguous SIMD loads.

In Kokkos, **default `View` layout is execution-space dependent**: `LayoutLeft` on GPU (`CUDA`/`HIP`/`SYCL`) and `LayoutRight` on CPU (`OpenMP`/`Serial`). Hardcoding the wrong `Iterate` order or mismatching Fortran's column-major (`LayoutLeft`) layout causes severe slowdowns on one or both targets.

## The fix

1. **Match `MDRangePolicy` iteration order to `View` layout** (for Fortran-interop `LayoutLeft` views, always iterate `Left`):

```cpp
// BEFORE: Strided accesses on BOTH GPU warps and CPU cache lines!
using View3D = Kokkos::View<double***, Kokkos::LayoutLeft>;
Kokkos::parallel_for("advect_bad",
  Kokkos::MDRangePolicy<Kokkos::Rank<3, Kokkos::Iterate::Right, Kokkos::Iterate::Right>>(
      {0, 0, 0}, {ni, nj, nk}),
  KOKKOS_LAMBDA(int i, int j, int k) {
    out(i, j, k) = in(i, j, k) + flux(i, j, k); // k varies fastest, stride = ni * nj!
  });

// AFTER: Unit-stride i varies fastest -> coalesced GPU warps + contiguous CPU SIMD
Kokkos::parallel_for("advect_good",
  Kokkos::MDRangePolicy<Kokkos::Rank<3, Kokkos::Iterate::Left, Kokkos::Iterate::Left>>(
      {0, 0, 0}, {ni, nj, nk}, {32, 4, 1}),
  KOKKOS_LAMBDA(int i, int j, int k) {
    out(i, j, k) = in(i, j, k) + flux(i, j, k); // i varies fastest, stride = 1
  });
```

2. **For pure C++ multi-backend code** (no Fortran layout constraint), use default `View` layout and let Kokkos's default `MDRangePolicy<Rank<3>>` match the execution space, OR choose `LayoutLeft` with explicit `Iterate::Left` if column-vectorized `i` is your natural fast axis.
3. **Preserve Fortran halo indices cleanly** with `Kokkos::Experimental::OffsetView` (using `LayoutLeft`) instead of copying or shifting pointers.
4. **Avoid `LayoutStride` in hot loops**: If slicing with `Kokkos::subview`, slice along the outermost (slowest-varying) dimension so the resulting subview stays contiguous.

## Verification

- **Numerical (B4B-preserving)**: Run under strict IEEE 754 flags (`library/fp-repro-checks.md`) on both CPU (`OpenMP`/`Serial`) and GPU (`CUDA`/`HIP`/`SYCL`). Expect **`0 ULP`** exact match against the original kernel.
- **GPU profile (`ncu`)**: Re-run `ncu --section MemoryWorkloadAnalysis -k regex:"advect" -c 1` and verify global load/store sectors per request drop toward ideal (`4` for FP64 / `2` for FP32 per 32-thread warp) and DRAM bandwidth climbs toward the roofline ceiling.
- **CPU profile (`perf stat`)**: Verify `L1-dcache-load-misses` drops and wall-clock time improves on `OpenMP`.

## Presenting this to the user

Show:
1. The layout vs. iteration order mismatch (`LayoutLeft` with `Iterate::Right` -> `Iterate::Left`).
2. Before/after `ncu` sectors-per-request and memory throughput (plus CPU `OpenMP` parity).
3. Confirmation of `0 ULP` IEEE 754 identity across Host and Device builds.
