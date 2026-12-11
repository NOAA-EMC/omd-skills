# Pattern Triggers: From Source Code Review

Use this file when reviewing existing C++ or Kokkos source code **without** profiling data. First separate **Kokkos / Portable** files from **Host-Only C++** files, then match smells below and open only the corresponding `patterns/<name>.md`.

## Part A: Kokkos / Portable Code Smells

| Source Code Smell | Pattern | File |
| :--- | :--- | :--- |
| `MDRangePolicy` `Iterate::Right` on `LayoutLeft` View (or `Iterate::Left` on `LayoutRight`), or innermost loop varies non-unit-stride index | View Layout & Coalescing | `patterns/kokkos-view-layout.md` |
| Nested loops (columns × levels, blocks × cells) written as outer host loop launching many small `parallel_for`s, or flattened `RangePolicy` with per-column serial inner loops | Hierarchical Team Parallelism | `patterns/kokkos-hierarchical-teams.md` |
| Repeated reads/writes of column or halo temporaries in global `View`s inside a `TeamPolicy` kernel | Scratchpad Tiling | `patterns/kokkos-scratch-tiling.md` |
| Monolithic `KOKKOS_LAMBDA` capturing >15–20 Views/scalars with deep local arrays, OR back-to-back trivial `parallel_for`s over the same array | Register Pressure & Kernel Fusion/Splitting | `patterns/kokkos-register-fusion.md` |
| `Kokkos::fence()`, `deep_copy()`, `create_mirror_view()`, or host-scalar `parallel_reduce` inside a timestep loop; hardcoded `Kokkos::Cuda` or fixed team sizes (`128`/`256`) | Sync Traps & Async Overlap | `patterns/kokkos-sync-and-overlap.md` |
| Multiple read/write `Kokkos::View`s in the same kernel without `const` value types or `Kokkos::MemoryTraits<Kokkos::Restrict>` | Missing `Restrict` Trait | `patterns/missing-restrict.md` |
| Innermost `ThreadVectorRange` or host-CPU physics loop is scalar where portable vector types apply | `Kokkos::Experimental::simd` / Vectorization | `patterns/simd-upconversion.md` |

## Part B: Host-Only C / C++ & Shared Multithreading Smells

| Source Code Smell | Scope | Pattern | File |
| :--- | :--- | :--- | :--- |
| Hot loop updates a single floating-point scalar (`sum += a[i] * b[i]`) with no unrolling or parallel reduction | Both | Parallel Accumulator | `patterns/parallel-accumulator.md` |
| Pointer parameters in C/C++ kernels (`double* out, const double* in`) lack `__restrict__` | Host C++ | Missing `restrict` | `patterns/missing-restrict.md` |
| Hot compute loop on x86 uses scalar math or 128-bit SSE intrinsics without AVX2/AVX-512 path or runtime dispatch | Host C++ | SIMD Upconversion | `patterns/simd-upconversion.md` |
| Array of per-thread counters/structs (`struct Stats per_thread[N]`) without `alignas(64)` padding | Both | False Sharing | `patterns/false-sharing.md` |
| Global `std::atomic<T>` or `Kokkos::atomic_add` incremented inside a hot parallel loop for counters/stats | Both | Per-CPU / Per-Thread Stats | `patterns/per-cpu-stats.md` |
| Custom spinlock loops directly on `compare_exchange_weak` / `exchange` without a relaxed read loop | Host C++ | TTAS Spinlock | `patterns/ttas.md` |
| `std::mutex` guards a read-mostly lookup table or configuration cache across worker threads | Host C++ | Mutex to RWLock | `patterns/mutex-to-rwlock.md` |
| Hand-written AVX/AVX2/AVX-512 inline assembly or intrinsics without `_mm256_zeroupper()` before non-AVX calls | Host C++ | Missing `vzeroupper` | `patterns/missing-vzeroupper.md` |
| Error-reporting, abort, or warning functions called inside hot loops lack `[[gnu::cold]]` / `[[unlikely]]` | Both | Cold Path Annotation | `patterns/cold-path-annotation.md` |

## Part C: Distributed MPI & Multi-Node Code Smells

| Source Code Smell | Scope | Pattern | File |
| :--- | :--- | :--- | :--- |
| `Kokkos::deep_copy` to host mirror right before `MPI_Isend` and back after `MPI_Waitall` on GPU-aware clusters; missing `exec.fence()` before GPU-aware MPI | MPI + Kokkos | GPU-Aware MPI & Device Packing | `patterns/mpi-gpu-aware-staging.md` |
| Blocking `MPI_Send`/`MPI_Sendrecv` or `MPI_Waitall` immediately after `MPI_Isend` with no interior compute in between; `MPI_Isend` posted before `MPI_Irecv`; per-field tiny halo messages | MPI + Kokkos | Halo Overlap & Message Aggregation | `patterns/mpi-halo-overlap.md` |
| Identical fixed-neighbor `MPI_Isend`/`MPI_Irecv` or fixed-topology collectives recreated every timestep across 1000s of steps; OpenMP threads synchronize before a single send | MPI Distributed | Persistent & Partitioned MPI (MPI-4) | `patterns/mpi-persistent-partitioned.md` |
| Multiple consecutive scalar `MPI_Allreduce` calls; leftover debug `MPI_Barrier` inside time loops; blocking `MPI_Allreduce` with independent local work available | MPI Distributed | Collective & Load-Imbalance Triage | `patterns/mpi-collective-bottlenecks.md` |
| Single-field blocking halo calls on multi-block grids (or host-staged seam rotations), or unbatched exchanges / strided indirect gather-scatter pack loops on unstructured meshes | MPI + Kokkos | Structured & Unstructured Mesh Halos | `patterns/mpi-mesh-halo-patterns.md` |
| `MPI_Gather` to Rank 0 before writing files, `MPI_Bcast` after Rank-0 read, or independent `MPI_File_write_at` instead of collective `_at_all` | MPI Distributed | Parallel MPI-IO & Rank-0 Serialization | `patterns/mpi-io-and-rank0-serialization.md` |
| `MPI_Init_thread(MPI_THREAD_MULTIPLE)` used when only master thread communicates; MPI calls inside `#pragma omp critical`; `MPI_Type_create_subarray` on GPU `View.data()` | MPI + Kokkos | Thread Safety, Placement & Datatypes | `patterns/mpi-thread-safety-and-placement.md` |

---

## Review Hygiene Rules

1. **Always check portability before suggesting x86 intrinsics**: Consult `library/portability-guardrails.md` if any Kokkos headers or `KOKKOS_INLINE_FUNCTION` macros appear in the translation unit.
2. **Never claim a measured speedup from static review alone**: Label source-review findings as *hypothesized bottlenecks* and recommend the exact `nsys`/`ncu` or `perf` verification command from the pattern file.
3. **Preserve IEEE 754 semantics**: Flag any suggestion that reorders FP sums (`parallel-accumulator`, loop fusion, `parallel_reduce`) with the verification tolerances in `library/fp-repro-checks.md`.
