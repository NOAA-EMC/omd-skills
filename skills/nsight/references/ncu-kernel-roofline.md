# Nsight Compute (`ncu`) Kernel Roofline & Occupancy Follow-Up

Use `nsys` for system-wide timeline, CPU Host baselines, and H2D/D2H PCIe transfer checks (`Stage 1` & `Stage 6`). Use `ncu` only when zoom-in inspection of a single ported Kokkos GPU kernel is needed to diagnose memory coalescing, register pressure, or occupancy bottlenecks.

## Targeted Single-Kernel Collection

Filter by kernel regex (`-k`) and limit launch count (`-c 1`) so profiling completes quickly:

```bash
ncu --set basic --section SpeedOfLight_RooflineChart --section MemoryWorkloadAnalysis \
  -k regex:"advect_3d" -c 1 --csv --log-file reports/ncu_advect.csv ./build_cuda/model_exe
```

## Interpreting Common Fortran -> Kokkos Bottlenecks

1. **Un-coalesced Global Loads (`L1TEX` excessive sectors/request)**:
   - Verify the `Kokkos::View` uses `Kokkos::LayoutLeft` (matching Fortran column-major indexing) when thread index `0` (`i`) varies fastest in `MDRangePolicy<Rank<3, Iterate::Left, Iterate::Left>>`.
   - Using `Iterate::Right` on a `LayoutLeft` View causes strided warp accesses on GPU while thrashing L1 cache lines on CPU!
2. **Low Occupancy from Register Spill (`LaunchStats` > 64-96 regs/thread)**:
   - Large Fortran physics subroutines ported as a single monolithic `KOKKOS_LAMBDA` capture dozens of local scalars/arrays. Split independent vertical column stages or pass `Kokkos::ScratchMemorySpace` team scratch views.
3. **Log Reusable Tuning Wins**:
   - Record tile sizes (e.g., `{32, 4, 1}` for `LayoutLeft` 3D stencils), scratchpad usage, or occupancy fixes via `chiefport-mcp:log_finding(category="perf_tip", ...)`.
