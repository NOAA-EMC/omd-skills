# Pattern Triggers: From GPU Profiling Output

Use this file when you have **NVIDIA Nsight Systems (`nsys`)**, **Nsight Compute (`ncu`)**, **AMD rocprof**, **Intel VTune GPU**, or **Kokkos-Tools** profiling output for a Kokkos application.

Read the quick-match table, confirm using the matching paragraph below, and open **only** the matched `patterns/<name>.md` file(s). If `ncu` roofline data has not yet been collected for a single hot kernel, consult `../../nsight/references/ncu-kernel-roofline.md`.

## Quick-Match Table

| GPU Profiler / Kokkos-Tools Signal | Pattern | File |
| :--- | :--- | :--- |
| Low global load/store coalescing efficiency (`L1TEX` excessive sectors/request, low DRAM throughput vs. roofline, strided `View` accesses) | View Layout & Coalescing | `patterns/kokkos-view-layout.md` |
| Low warp/wavefront utilization or high launch overhead across many small nested column/stencil kernels; flat `RangePolicy`/`MDRangePolicy` underutilizing SMs | Hierarchical Team Parallelism | `patterns/kokkos-hierarchical-teams.md` |
| Memory-bound roofline with high L1/L2 miss rates and repeated global loads/stores of intermediate column or stencil arrays | Scratchpad Tiling | `patterns/kokkos-scratch-tiling.md` |
| High registers/thread (`>64–96`), local memory spills (`lmem`), or low achieved occupancy; OR many tiny memory-bound kernels back-to-back | Register Pressure & Kernel Fusion/Splitting | `patterns/kokkos-register-fusion.md` |
| GPU timeline idle gaps between kernels, PCIe H2D/D2H transfers `>25%` of runtime (`cuda_gpu_mem_time_sum`), or UVM page faults | Sync Traps & Async Overlap | `patterns/kokkos-sync-and-overlap.md` |
| Multi-node `nsys --trace=mpi` shows host-staged MPI copies, serialized MPI waits, or collective scaling walls | MPI Communication Patterns | `triggers/from-mpi-profile.md` |
| Kernel disassembles with redundant global reloads of `View` elements despite read-only inputs (compiler conservatively assumes `View` aliasing) | Missing `Restrict` Trait | `patterns/missing-restrict.md` |
| Single-thread or serialized reduction inside a kernel, or low IPC on reduction loops | Parallel Accumulator / Reduction | `patterns/parallel-accumulator.md` |
| Hot symbol is inside a vendor/math GPU library (`cublas`, `cufft`, `rocblas`, `hipfft`, `kokkoskernels`) rather than application kernels | Library Version / Backend Check | `patterns/library-version-upgrade.md` |

---

## Pattern Confirmations

### View Layout & Coalescing (`patterns/kokkos-view-layout.md`)
Nsight Compute `MemoryWorkloadAnalysis` reports low global load/store efficiency (many 32-byte sectors fetched per request, e.g., >4 sectors/request for FP64 or >2 for FP32) or uncoalesced global accesses. In Kokkos, this almost always comes from mismatching loop iteration order against `View` memory layout—most commonly iterating with `Iterate::Right` over a Fortran-compatible `LayoutLeft` `View`, or indexing the leftmost dimension in the outer loop on a GPU. Fixing layout/iteration alignment routinely yields 3–10x bandwidth gains without touching algorithm math.

### Hierarchical Team Parallelism (`patterns/kokkos-hierarchical-teams.md`)
`nsys` or `ncu` shows underutilized SMs, poor warp occupancy, or excessive kernel launch latency on nested physics columns or block-structured grids (e.g., launching a separate `parallel_for` per vertical level or flattening a 2D/3D column loop where work per column has sequential vertical dependencies). Refactoring to `Kokkos::TeamPolicy` with `TeamThreadRange` and `ThreadVectorRange` exposes two extra levels of hardware parallelism while enabling shared scratchpad memory and portable `Kokkos::AUTO` sizing.

### Scratchpad Tiling (`patterns/kokkos-scratch-tiling.md`)
`ncu` `SpeedOfLight_RooflineChart` places the kernel below the HBM memory-bandwidth ceiling with low L1/L2 hit rates, while source inspection shows intermediate column profiles, stencil halos, or lookup tables read repeatedly from global memory by threads in the same team. Promoting reused working arrays into team Level-0 scratchpad memory (`team.team_scratch(0)`) keeps traffic in on-chip SRAM while preserving portability across CUDA, HIP, SYCL, and OpenMP.

### Register Pressure & Kernel Fusion/Splitting (`patterns/kokkos-register-fusion.md`)
Two opposite profiler signatures route here. First, `ncu` `LaunchStats` shows >64–96 registers/thread, non-zero local memory spills (`local_load`/`local_store`), or occupancy capped by register file limits—typical of monolithic Fortran physics subroutines ported into a single giant `KOKKOS_LAMBDA` (fix: split stages, trim captures, or apply portable `Kokkos::LaunchBounds`). Second, `nsys` shows a chain of tiny, memory-bound kernels reading and writing the same global `View` arrays between launches (fix: fuse producers/consumers when register count stays safe).

### Sync Traps & Async Overlap (`patterns/kokkos-sync-and-overlap.md`)
`nsys` timeline (`cuda_gpu_mem_time_sum` and `cuda_api_sum`) reveals >25% runtime in H2D/D2H copies, unexpected `cudaDeviceSynchronize` calls inside time loops, UVM page migration faults, or idle GPU gaps while CPU/MPI halo exchanges execute. Common causes include `Kokkos::parallel_reduce` writing into a host scalar (implicit global fence), `deep_copy` inside inner loops, or running interior and boundary kernels on the same default stream instead of non-blocking execution space instances.

### Missing `Restrict` Trait (`patterns/missing-restrict.md`)
`ncu` source view or PTX/SASS shows repeated `LDG` loads of invariant `const` `View` data inside an inner loop because the compiler cannot prove an output `View` does not alias an input `View`. Adding `Kokkos::MemoryTraits<Kokkos::Restrict>` (and `const` value types on read-only views) lets NVCC, HIPCC, DPC++, and host compilers hoist loads into registers and vectorize cleanly.

### Parallel Accumulator / Reduction (`patterns/parallel-accumulator.md`)
A kernel or team-level inner loop performs a serial floating-point accumulation (`sum += ...`) over a vertical column or stencil with high dependency stalls (`Stall Math Pipe Throttle` or `Stall Short Scoreboard` / long FP latency chains). Breaking the dependency chain with independent accumulators or Kokkos team/vector reductions increases ILP, subject to IEEE 754 reassociation checks in `library/fp-repro-checks.md`.

### Library Version / Backend Check (`patterns/library-version-upgrade.md`)
The dominant hotspot in `nsys` or `ncu` is inside an external math or I/O library (`libcublas`, `libcufft`, `libmkl`, `libnetcdf`, `libhdf5`) rather than user kernels. Verify the `spack-stack` module version and vendor backend linkage before attempting custom kernel rewrites.
