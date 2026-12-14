# Guidelines: Writing New Performance-Sensitive Fortran Code

Apply this checklist **before writing the first line** of a new scientific kernel, operator, or directive-offload addition. Getting layout, temporaries, and IEEE 754 rules right upfront is far cheaper than retrofitting after profiling.

## 1. Array Layout & Loop Order (All Fortran Code)

- **Declare for the traversal you need**: Fortran storage is column-major - the **first** index is unit-stride. For a field traversed column-by-column over levels, make the column/level axis first (`a(k, i, j)` with `k` innermost); for a field traversed along `i`, declare `a(i, j, k)` with `i` innermost. Prefer the unit-stride dimension in the innermost loop when dependencies and profiling support that traversal. → `patterns/loop-order-column-major.md`.
- **Use a contiguity contract where it fits**: declare `contiguous` on hot assumed-shape dummies when callers can supply contiguous actuals. Declare explicit `intent` where applicable, pass whole arrays or contiguous sections (`a(:, j)`, `a(i1:i2, j, k)`), and never pass strided sections to hot subroutines. → `patterns/missing-intent-contiguous.md`.
- **Check hot array expressions for temporaries**: choose clear array syntax or loops. Use compiler diagnostics and measurements to check for materialized temporaries and extra memory passes before replacing an expression with a fused loop. → `patterns/array-temporaries.md`.
- **Splitting hot derived-type fields into component arrays** (SoA) is a design decision: do it at the data-structure level, not with per-call packing. → `patterns/aos-vs-soa.md`.

## 2. Scientific & IEEE 754 Compliance (All Scientific Code)

- **Explicit kinds everywhere**: `use iso_fortran_env, only : real64, int32` (or the project's kind module); write literals as `1.0_real64`. Mixed-kind arithmetic and integer division are silent performance (and correctness) bugs. → `patterns/kind-promotion.md`.
- **Verify floating-point flags**: use the project's build system to record the supported compiler flags that preserve the required numerical behavior. Use matching settings for the baseline and candidate. → `library/fp-repro-checks.md`.
- **Document FP reassociation at subroutine boundaries**: any `reduction(+:)` clause, multi-accumulator loop, `!$omp simd` reduction, or intrinsic swap (`SUM` vs explicit loop) changes summation order by rounding epsilon. Document expected tolerances upfront. → `library/fp-repro-checks.md`.
- **Make helpers `PURE`/`ELEMENTAL` when they are pure**: these attributes express procedure semantics. Check compiler reports to see whether hot calls inline or vectorize. → `patterns/non-inlined-calls.md`.

## 3. Host CPU Loops, Reductions & Vectorization

- **Preserve reduction order by default**: when a profile shows a reduction bottleneck, try multiple accumulators or a supported directive reduction only if the numerical contract permits reassociation. Document the change and verify it against the baseline. → `patterns/parallel-accumulator.md`.
- **Measure intrinsics in hot paths**: compare `SUM`, `DOT_PRODUCT`, `MAXVAL`, or `MATMUL` with alternatives only when the profile identifies a bottleneck. Account for stride, temporary arrays, and arithmetic order. → `patterns/slow-intrinsics.md`.
- **Keep loop bodies call- and branch-light**: outline rare diagnostics to a cold subroutine, hoist branches/masks out of the innermost loop, and only then consider `!$omp simd`. → `patterns/simd-vectorization-blockers.md`, `patterns/cold-path-diagnostics.md`.
- **Allocate once, reuse**: scratch arrays are allocated at initialization (module state or an explicit workspace type), never per timestep/per column. Beware large automatic arrays: they pay stack setup/zeroing per call and can overflow. → `patterns/allocate-in-inner-loop.md`.
- **Plan thread-private accumulation** for counters/diagnostics: no `!$omp atomic`/`critical` in parallel loops; combine once at region end, cache-line-aligned per thread. → `patterns/per-thread-stats.md`, `patterns/false-sharing.md`.
- **Check the vectorization report in CI**: compile hot modules with `-fopt-info-vec-all` / `-Qopt-report` and fail review on "not vectorized" regressions in named kernels. → `library/compiler-and-vectorization.md`.

## 4. GPU Directives (OpenACC / OpenMP Target)

- **One data region per run segment**: `!$acc data copy(...)` / `!$omp target data map(...)` around the timestep loop; use OpenACC `present(...)` or OpenMP mappings as appropriate. Use OpenMP `use_device_addr` when host-side code such as GPU-aware MPI needs the mapped device address. Data clauses on individual kernels inside loops are the #1 offload pessimization. → `patterns/gpu-data-movement.md`.
- **Map loops to the hardware hierarchy deliberately**: columns x levels to `gang/worker/vector` (OpenACC) or `teams/distribute/thread` (OpenMP target), level loop innermost when it owns the unit-stride index; `collapse(2)` the column nest instead of launching per level. → `patterns/gpu-kernel-launch-overhead.md`.
- **No hardcoded gang/team sizes** tuned for one GPU; omit size clauses unless profiling proves otherwise. → `library/portability-guardrails.md`.
- **Host build stays valid Fortran**: directives are comments to a host compiler - kernel bodies must compile and run correctly with directives ignored. → `library/portability-guardrails.md`.

## 5. Distributed MPI & GPU-Aware Communication

- **Design for GPU-aware MPI with a clean host-staging fallback**: pack halos on the device into contiguous 1D buffers with Fortran loops, wait the producing async queue, expose the device address (`host_data use_device_ptr` / `target data use_device_addr`), and call MPI directly when GPU-aware MPI is enabled (or `update host/device` via pinned buffers when disabled). → `library/mpi-gpu-aware.md`, `patterns/mpi-gpu-aware-staging.md`.
- **Always pre-post `MPI_Irecv` before `MPI_Isend`** and aggregate all fields for one neighbor into one message per exchange. → `patterns/mpi-halo-overlap.md`.
- **Split interior vs. boundary compute from day one** so interior points update while halo MPI is in flight. → `patterns/mpi-halo-overlap.md`.
- **Use persistent requests (`MPI_Send_init`/`MPI_Recv_init`, `MPI_Allreduce_init`)** for static-topology timestep loops, and consider MPI-4 partitioned comms (`MPI_Psend_init`/`MPI_Pready`) for multi-threaded halo packing. → `patterns/mpi-persistent-partitioned.md`.
- **Batch scalar `MPI_Allreduce` diagnostics** into a single vector call, never leave `MPI_Barrier` inside timestep loops, and document collective FP reproducibility expectations. → `patterns/mpi-collective-bottlenecks.md`, `library/fp-repro-checks.md`.
- **Prefer `MPI_THREAD_FUNNELED`** (MPI called by the master thread outside `!$omp parallel`) over `MPI_THREAD_MULTIPLE` unless profiling proves concurrent MPI calls pay; verify derived-datatype dimension order with an asymmetric test before trusting ported C examples. → `patterns/mpi-thread-safety-and-placement.md`.
- **Match halo design to mesh topology**: on structured multi-block/curvilinear grids, batch multi-field updates and apply face-seam rotations in the unpack loop; on unstructured meshes, coalesce indirect gather/scatter along the contiguous first index and reorder interior vs. boundary elements for overlap. → `patterns/mpi-mesh-halo-patterns.md`.
- **Never serialize 3D file I/O through Rank 0**: use collective `MPI_File_read_at_all`/`MPI_File_write_at_all`, parallel NetCDF-4 (`NC_MPIIO` + `NC_COLLECTIVE` via `nf90` with a parallel file), PnetCDF/PIO, or dedicated async I/O quilt ranks. → `patterns/mpi-io-and-rank0-serialization.md`.
- **Pick one MPI binding** (`mpi_f08` preferred) per program and record it in the build log. → `library/mpi-gpu-aware.md`.
