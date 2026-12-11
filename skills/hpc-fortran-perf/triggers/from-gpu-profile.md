# Pattern Triggers: From GPU Profiling Output

Use this file when you have **NVIDIA Nsight Systems (`nsys`)**, **Nsight Compute (`ncu`)**, **AMD rocprof**, or a **`nvfortran -Minfo=accel,vect`** report for a Fortran application using **OpenACC**, **OpenMP target**, or legacy **CUDA Fortran**.

Read the quick-match table, confirm using the matching paragraph below, and open **only** the matched `patterns/<name>.md` file(s). If `ncu` roofline data has not yet been collected for a single hot kernel, consult `../../nsight/references/ncu-kernel-roofline.md`. For application-level porting decisions (which kernels to offload first), use the sibling `nsight-port-cpu-to-gpu` skill; this skill tunes already-offloaded kernels.

## Quick-Match Table

| GPU Profiler / `-Minfo=accel` Signal | Pattern | File |
| :--- | :--- | :--- |
| `cuda_gpu_mem_time_sum` shows H2D/D2H (or `!$acc update`) transfers `>25%` of runtime; `-Minfo` reports implicit `copyin`/`copyout`/`tofrom` on most kernels | Data Movement & Data Clauses | `patterns/gpu-data-movement.md` |
| `nsys` shows hundreds of tiny kernels (`<10 us` each), one launch per vertical level/column; low SM occupancy from flat mapping | Kernel Launch Overhead & Parallel Mapping | `patterns/gpu-kernel-launch-overhead.md` |
| Back-to-back elementwise kernels over the same arrays with low register counts; each kernel pays full global-memory round-trips | Kernel Fusion (in `gpu-kernel-launch-overhead.md`) | `patterns/gpu-kernel-launch-overhead.md` |
| `ncu` `LaunchStats` shows `>64-96` registers/thread, local-memory spills, or low occupancy in a monolithic ported physics kernel | Kernel Splitting / Register Pressure (in `gpu-kernel-launch-overhead.md`) | `patterns/gpu-kernel-launch-overhead.md` |
| Low global coalescing efficiency; innermost device loop varies a non-unit-stride index because host loop order was ported verbatim from a C-style nest | Loop Order & Column-Major Layout | `patterns/loop-order-column-major.md` |
| Non-contiguous assumed-shape dummies or section arguments force implicit copies before every kernel | Missing `INTENT`/`CONTIGUOUS` | `patterns/missing-intent-contiguous.md` |
| Serial reduction inside a kernel (single thread accumulating over levels/elements) with latency stalls | Parallel Accumulator | `patterns/parallel-accumulator.md` |
| Memory-bound roofline with repeated global loads/stores of intermediate column/stencil arrays | Cache Blocking (`!$acc cache` / local tiles) | `patterns/cache-blocking.md` |
| Multi-node `nsys --trace=mpi` shows host-staged MPI copies, serialized MPI waits, or collective scaling walls | MPI Communication Patterns | `triggers/from-mpi-profile.md` |
| Hot symbol is inside a vendor GPU math library (`cublas`, `cufft`, `rocblas`, `hipfft`) rather than application kernels | Library Version / Backend Check | `patterns/library-version-upgrade.md` |

---

## Pattern Confirmations

### Data Movement & Data Clauses (`patterns/gpu-data-movement.md`)
`nsys` timeline (`cuda_gpu_mem_time_sum`) reveals >25% runtime in H2D/D2H copies, or `nvfortran -Minfo=accel` prints `Generating implicit copyin/copyout for ...` on kernel after kernel. The classic cause is a data clause (`copyin`, `copyout`, `tofrom`) on every kernel inside a timestep loop instead of one outer `!$acc data` / `!$omp target data` region with `present(...)` kernels inside; unified-memory page faults on first touch are the same disease with implicit paging.

### Kernel Launch Overhead & Parallel Mapping (`patterns/gpu-kernel-launch-overhead.md`)
`nsys` shows a launch storm: one tiny `!$acc parallel loop` per vertical level or per column, each a few microseconds, paying ~5-15 us launch latency and underfilling the GPU. Collapsing the level/column loops for the device (`collapse(2)`, `gang/worker/vector` or `teams/distribute/thread` mapped to columns x levels) launches one kernel over the whole nest. The opposite signature in the same file: `ncu` shows >64-96 registers/thread and local spills in one monolithic ported routine - split stages or trim captured state instead of fusing further. Back-to-back trivial elementwise kernels over the same arrays route to the fusion half of the same pattern.

### Loop Order & Column-Major Layout (`patterns/loop-order-column-major.md`)
`ncu` reports low sectors-per-request / poor coalescing because the device loop's innermost index is not the Fortran unit-stride (first) index - typically a C-ordered nest transliterated into Fortran without swapping loop order, or a declaration like `a(k,j,i)` traversed `i`-innermost. Interchanging loops so the first index is innermost restores coalescing on device and vectorization on host from the same source.

### Missing `INTENT`/`CONTIGUOUS` (`patterns/missing-intent-contiguous.md`)
`-Minfo=accel` shows implicit copies of whole assumed-shape dummies or section arguments at every kernel entry. Non-contiguous sections (`a(:,j)`, strided slices) cannot be device-resident as-is; either pass contiguous whole arrays with `contiguous` dummies or pack explicitly into a contiguous buffer inside the data region.

### Parallel Accumulator (`patterns/parallel-accumulator.md`)
A kernel performs a serial floating-point accumulation (`sum = sum + ...` in one thread) over a column or stencil with high dependency stalls. Multiple partial accumulators per thread, then a directive reduction across the mapping, increases ILP - subject to IEEE 754 reassociation checks in `library/fp-repro-checks.md`.

### Cache Blocking (`patterns/cache-blocking.md`)
`ncu` places the kernel below the HBM bandwidth ceiling with low L1/L2 hit rates while neighboring points/levels are reloaded from global memory. Tiling into `!$acc cache`-visible local arrays or explicit `BLOCK` scratch keeps reuse on-chip; note compiler cache directives are hints - verify dram bytes in `ncu` actually dropped.

### Library Version / Backend Check (`patterns/library-version-upgrade.md`)
The dominant hotspot in `nsys` or `ncu` is inside an external math or I/O library (`libcublas`, `libcufft`, `libmkl`, `libnetcdf`, `libhdf5`) rather than user kernels. Verify the `spack-stack` module version and vendor backend linkage before attempting custom kernel rewrites.
