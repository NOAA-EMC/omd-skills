# Guidelines: Writing New Performance-Sensitive C++ & Kokkos Code

Apply this checklist **before writing the first line** of a new scientific kernel, operator, or Stage 4 ChiefPort translation. Getting layout, portability, and IEEE 754 rules right upfront is far cheaper than retrofitting after profiling.

## 1. Kokkos Portability & Memory Layout (All Kokkos Code)

- **Use default portable spaces**: Never hardcode `Kokkos::Cuda`, `Kokkos::CudaSpace`, `Kokkos::Hip`, or `Kokkos::SYCL` in kernel signatures. Parameterize on `ExecSpace = Kokkos::DefaultExecutionSpace` (or `Kokkos::DefaultMemorySpace` / `Kokkos::DefaultHostMemorySpace` in Kokkos 5.3+). → `library/portability-guardrails.md`.
- **Match `View` layout to iteration order**:
  - For Fortran-interop arrays (`iso_c_binding`), use `Kokkos::LayoutLeft` and vary the first index (`i`) fastest (`MDRangePolicy<Rank<3, Iterate::Left, Iterate::Left>>` or `ThreadVectorRange` on `i`).
  - For pure C++ Kokkos arrays, prefer default `View` layout (`LayoutLeft` on GPU, `LayoutRight` on CPU) or explicitly match loop order to the chosen layout. → `patterns/kokkos-view-layout.md`.
- **Preserve non-1 Fortran halo bounds safely**: Use `Kokkos::Experimental::OffsetView` rather than manual offset arithmetic scattered through index expressions.
- **Keep host/device transfers outside time loops**: Use `Kokkos::DualView` or allocate persistent device `View`s once; never call `create_mirror_view_and_copy` or `Kokkos::fence()` inside inner loops. → `patterns/kokkos-sync-and-overlap.md`.
- **Start with `Kokkos::AUTO` on `TeamPolicy`**: Never hardcode GPU team sizes (`128`, `256`) or vector lengths (`32`). Use `Kokkos::TeamPolicy<>(n_teams, Kokkos::AUTO)` and tune only with profiling evidence. → `patterns/kokkos-hierarchical-teams.md`.
- **Mark non-aliasing read-only views**: Use `const` value types (`View<const double**, ...>`) and `Kokkos::MemoryTraits<Kokkos::Restrict>` when input and output views do not overlap. → `patterns/missing-restrict.md`.
- **Watch `KOKKOS_LAMBDA` register bloat**: Capture only the Views and scalars needed; stage multi-step column physics through `team.team_scratch(0)` when intermediates are reused across levels. → `patterns/kokkos-scratch-tiling.md`, `patterns/kokkos-register-fusion.md`.

## 2. Scientific & IEEE 754 Compliance (All Scientific Code)

- **Never use `std::isnan` / `std::isfinite` in device code**: Include `<Kokkos_MathematicalFunctions.hpp>` and use `Kokkos::isnan(x)`, `Kokkos::isfinite(x)`, `Kokkos::sqrt(x)`, etc.
- **Never rely on `-ffast-math` or `-fp-model=fast`**: Write code that is fast under strict IEEE 754 flags (`-fno-fast-math -ffp-contract=off`, `--fmad=false`). → `library/fp-repro-checks.md`.
- **Document FP reassociation at function boundaries**: Any multi-accumulator loop, SIMD reduction, or `Kokkos::parallel_reduce` changes summation order by rounding ε. Document expected ULP tolerances upfront. → `library/fp-repro-checks.md`.

## 3. Host-Only C / C++ Pointers, Accumulators & SIMD

- **Add `__restrict__` to non-aliased pointer parameters** (`const double* __restrict__ in, double* __restrict__ out`) and mark read-only buffers `const`. → `patterns/missing-restrict.md`.
- **Avoid single-accumulator reduction loops**: Use ≥4 independent accumulators (`s0..s3`) in latency-bound host FP reductions (documenting rounding ε). → `patterns/parallel-accumulator.md`.
- **Choose portable SIMD vs. host x86 SIMD intentionally**:
  - Inside Kokkos kernels: use `Kokkos::Experimental::simd<double>` (`<Kokkos_SIMD.hpp>`) or `ThreadVectorRange`.
  - Inside host-only x86 C++: target AVX2/AVX-512 with **runtime CPU dispatch** (`library/cpu-dispatch.md`), include a scalar tail for `N % width`, and call `_mm256_zeroupper()` at AVX↔SSE boundaries. → `patterns/simd-upconversion.md`, `patterns/missing-vzeroupper.md`.
- **Mark cold error/logging helpers `[[gnu::cold]]`**: Keep exception, abort, and diagnostic formatting out of hot instruction cache lines. → `patterns/cold-path-annotation.md`.

## 4. Multithreaded & OpenMP Concurrency

- **Pad per-thread structs to 64 bytes (`alignas(64)`)**: Prevent false sharing across OpenMP / `std::thread` workers. → `patterns/false-sharing.md`.
- **Accumulate stats per-thread, not via global atomics**: Reduce once after the parallel region. → `patterns/per-cpu-stats.md`.
- **Use TTAS for custom spinlocks and `std::shared_mutex` for read-mostly state** (host-only C++). → `patterns/ttas.md`, `patterns/mutex-to-rwlock.md`.

## 5. Distributed MPI & GPU-Aware Communication

- **Design for GPU-aware MPI with a clean host-staging fallback**: Pack halos on the device into contiguous 1D `Kokkos::View` buffers, fence the packing execution space instance (`exec_halo.fence()`), and pass `d_send.data()` directly when GPU-aware MPI is enabled (or `deep_copy` via a pinned host mirror when disabled). → `library/mpi-gpu-aware.md`, `patterns/mpi-gpu-aware-staging.md`.
- **Always pre-post `MPI_Irecv` before `MPI_Isend`** and aggregate all fields going to the same neighbor into one message per halo exchange. → `patterns/mpi-halo-overlap.md`.
- **Split interior vs. boundary compute from day one** so interior kernels execute on an independent execution space instance (`partition_space`) while MPI halo traffic is in flight. → `patterns/mpi-halo-overlap.md`.
- **Use persistent requests (`MPI_Send_init`/`MPI_Recv_init`, `MPI_Allreduce_init`)** for static-topology timestep loops, and consider MPI-4 partitioned comms (`MPI_Psend_init`/`MPI_Pready`) for multi-threaded CPU halo packing. → `patterns/mpi-persistent-partitioned.md`.
- **Batch scalar `MPI_Allreduce` diagnostics** into a single vector call, never leave `MPI_Barrier` inside timestep loops, and document collective FP reproducibility expectations. → `patterns/mpi-collective-bottlenecks.md`, `library/fp-repro-checks.md`.
- **Prefer `MPI_THREAD_FUNNELED`** over `MPI_THREAD_MULTIPLE` unless profiling proves concurrent multi-threaded MPI calls are needed, and never pass non-contiguous `MPI_Type_create_subarray` directly on GPU device pointers. → `patterns/mpi-thread-safety-and-placement.md`.
- **Match halo design to mesh topology**: On structured multi-block/curvilinear grids, batch multi-field updates and keep face-seam vector rotations on-device. On unstructured graph-partitioned meshes, coalesce indirect gather/scatter pack kernels along the contiguous inner (`k`) axis (`LayoutLeft`), group fields per neighbor, and reorder interior vs. boundary elements for overlap. → `patterns/mpi-mesh-halo-patterns.md`.
- **Never serialize 3D file I/O through Rank 0**: Use collective `MPI_File_read_at_all`/`MPI_File_write_at_all`, parallel NetCDF-4/PnetCDF/PIO, or dedicated async I/O quilt ranks. → `patterns/mpi-io-and-rank0-serialization.md`.
