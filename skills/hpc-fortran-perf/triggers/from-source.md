# Pattern Triggers: From Source Code Review

Use this file when reviewing existing Fortran source code **without** profiling data. First separate **host-only Fortran** files from **directive-offloaded** (`!$acc`/`!$omp target`) and **MPI** routines, then match smells below and open only the corresponding `patterns/<name>.md`. Label every finding from this file a *hypothesized bottleneck* until a profile confirms it.

## Part A: Host Fortran Smells

| Source Code Smell | Pattern | File |
| :--- | :--- | :--- |
| Innermost loop is not the first (unit-stride) array index; declaration order and loop order disagree (`a(i,j,k)` with `k` innermost) | Loop Order & Column-Major Layout | `patterns/loop-order-column-major.md` |
| Chained whole-array assignments / `WHERE` blocks over 3D arrays in physics kernels (`out = a + s*b + tend`) | Array Temporaries | `patterns/array-temporaries.md` |
| Assumed-shape dummies without `CONTIGUOUS`; section arguments (`a(:,j)`, `a(i1:i2:2,:)`) passed to hot subroutines | Missing `INTENT`/`CONTIGUOUS` | `patterns/missing-intent-contiguous.md` |
| Calls, branches, modulo, or scalar `exp`/`sin`/`log` inside otherwise unit-stride hot loops; no `!$omp simd` anywhere | SIMD Vectorization Blockers | `patterns/simd-vectorization-blockers.md` |
| Single scalar accumulator in a straight-line hot loop (`sum = sum + a(i)*b(i)`, `DOT_PRODUCT` over strided slices) | Parallel Accumulator | `patterns/parallel-accumulator.md` |
| `SUM`/`MAXVAL`/`COUNT`/`MATMUL` intrinsics over non-unit-stride sections in hot paths | Slow Intrinsics | `patterns/slow-intrinsics.md` |
| Per-thread counter arrays indexed by `omp_get_thread_num()` without padding; `!$omp atomic`/`!$omp critical` inside parallel loops | False Sharing / Per-Thread Stats | `patterns/false-sharing.md`, `patterns/per-thread-stats.md` |
| `WRITE`/`STOP`/NaN diagnostics inline in hot loops | Cold Path Diagnostics | `patterns/cold-path-diagnostics.md` |
| `allocate`/`deallocate` (or large automatic arrays) inside timestep or per-column loops | Allocate-in-Loop | `patterns/allocate-in-inner-loop.md` |
| Hot loops over arrays of derived types (`grid(i)%temp`) or type-bound procedure calls per element | AoS vs SoA | `patterns/aos-vs-soa.md` |
| Hot loop body is a call to a non-`PURE` external procedure; circular `USE` associations between modules | Non-Inlined Calls | `patterns/non-inlined-calls.md` |
| Large stencil loops with no tiling consideration; working set far exceeds L2 | Cache Blocking | `patterns/cache-blocking.md` |
| Mixed `real`/`real*8`/`DBLE()` conversions and integer division in hot arithmetic | Kind Promotion | `patterns/kind-promotion.md` |

## Part B: GPU Directive Smells (`!$acc` / `!$omp target`)

| Source Code Smell | Pattern | File |
| :--- | :--- | :--- |
| `copyin`/`copyout`/`tofrom` (or `map`) clauses on kernels inside timestep loops instead of one outer data region | Data Movement & Data Clauses | `patterns/gpu-data-movement.md` |
| `!$acc update self/host(...)` every timestep; no `async` queues; `present(...)` missing where data is resident | Data Movement & Data Clauses | `patterns/gpu-data-movement.md` |
| One kernel launch per vertical level/column from a host loop; no `collapse` | Kernel Launch Overhead & Parallel Mapping | `patterns/gpu-kernel-launch-overhead.md` |
| Back-to-back trivial elementwise kernels over the same arrays; megakernel with dozens of captured arrays | Kernel Fusion/Splitting | `patterns/gpu-kernel-launch-overhead.md` |
| Device loop order differs from host order without reason; non-unit-stride index innermost on device | Loop Order & Column-Major Layout | `patterns/loop-order-column-major.md` |
| Hardcoded `num_gangs(256)` / `thread_limit(32)` tuned for one GPU | Parallel Mapping | `patterns/gpu-kernel-launch-overhead.md` |

## Part C: Distributed MPI & Hybrid Smells

| Source Code Smell | Scope | Pattern | File |
| :--- | :--- | :--- | :--- |
| `!$acc update` to host right before `MPI_Isend` and back after `MPI_Waitall` on GPU-aware clusters; no async-queue wait before passing device buffer to MPI | MPI + GPU | GPU-Aware MPI & Device Packing | `patterns/mpi-gpu-aware-staging.md` |
| Blocking `MPI_Send`/`MPI_Sendrecv`, or `MPI_Isend` immediately followed by `MPI_Waitall` with no interior compute between; `MPI_Isend` posted before `MPI_Irecv`; per-field tiny halo messages | MPI + GPU | Halo Overlap & Message Aggregation | `patterns/mpi-halo-overlap.md` |
| Identical fixed-neighbor `MPI_Isend`/`MPI_Irecv` (or fixed-topology collectives) recreated every timestep across 1000s of steps; OpenMP threads synchronize before a single send | MPI Distributed | Persistent & Partitioned MPI (MPI-4) | `patterns/mpi-persistent-partitioned.md` |
| Multiple consecutive scalar `MPI_Allreduce` calls; leftover debug `MPI_Barrier` inside time loops; blocking `MPI_Allreduce` with independent local work available | MPI Distributed | Collective & Load-Imbalance Triage | `patterns/mpi-collective-bottlenecks.md` |
| Single-field blocking halo calls on multi-block grids (or host-staged seam rotations), or unbatched exchanges / strided indirect pack loops on unstructured meshes | MPI + GPU | Structured & Unstructured Mesh Halos | `patterns/mpi-mesh-halo-patterns.md` |
| `MPI_Gather` to Rank 0 before writing files, Rank-0 read + `MPI_Bcast`, or independent `MPI_File_write_at` / serial `nf90_put_var` instead of collective `_at_all` | MPI Distributed | Parallel MPI-IO & Rank-0 Serialization | `patterns/mpi-io-and-rank0-serialization.md` |
| `MPI_Init_thread(MPI_THREAD_MULTIPLE)` when only the master thread communicates; MPI calls inside `!$omp parallel` guarded by `!$omp critical`; `MPI_Type_create_subarray` on strided sections with C-order dimension arrays | MPI + GPU | Thread Safety, Placement & Datatypes | `patterns/mpi-thread-safety-and-placement.md` |

---

## Review Hygiene Rules

1. **Always check portability before suggesting device-only constructs**: if `!$acc`/`!$omp target` directives or `cudafor` appear in the file, consult `library/portability-guardrails.md` - the host build must still compile and stay correct.
2. **Never claim a measured speedup from static review alone**: label source-review findings as *hypothesized bottlenecks* and recommend the exact `perf`/`nsys`/`ncu` or compiler-report verification command from the pattern file.
3. **Preserve IEEE 754 semantics**: flag any suggestion that reorders FP sums (`reduction` clauses, multi-accumulator loops, intrinsic swaps, kernel fusion enabling FMA contraction) with the verification tolerances in `library/fp-repro-checks.md`.
4. **Check the build flags before the source**: `-check all`/`-fcheck=all`, `-ffast-math`, or `-march=native` mismatches invalidate most micro-optimizations - see `library/compiler-and-vectorization.md`.
