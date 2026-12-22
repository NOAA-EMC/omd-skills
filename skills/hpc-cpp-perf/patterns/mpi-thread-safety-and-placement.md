# Pattern: MPI Thread Safety, Rank/GPU Placement & Device Datatypes

**Scope**: `[MPI + Kokkos]` — Applies to hybrid MPI+OpenMP and MPI+GPU (`CUDA`/`HIP`/`SYCL`) runs on multi-socket / multi-GPU HPC nodes.

## When to apply

- **MPI / CPU profiling signals (`perf`, `nsys --trace=mpi`, CrayPAT)**:
  - High lock contention inside `libmpi` (`pthread_mutex_lock`, `MPIR_Thread_cs_enter`) when running with `MPI_THREAD_MULTIPLE`.
  - Intra-node or inter-node GPU bandwidth is far below hardware spec (e.g., 50% of `osu_bw` peak) due to multiple ranks colliding on GPU 0 or communicating across the wrong NUMA/PCIe root complex.
  - GPU-aware MPI halo calls crawl because non-contiguous `MPI_Type_create_subarray` / `MPI_Type_vector` derived datatypes trigger hidden host-side or slow serial device pack/unpack inside MPI.
- **Source code signals**:
  - `MPI_Init_thread(..., MPI_THREAD_MULTIPLE, ...)` requested when only the master thread (outside OpenMP/Kokkos regions) actually calls MPI.
  - MPI calls placed inside `#pragma omp parallel` guarded by `#pragma omp critical`.
  - Non-contiguous 2D/3D `MPI_Type_create_subarray` passed directly with a GPU `View.data()` pointer.

## Why this is slow

1. **`MPI_THREAD_MULTIPLE` overhead**: Forces internal mutex locking (or fine-grained atomic synchronization) on every MPI call and progress poll, even when only one thread calls MPI.
2. **Wrong Rank-to-GPU / NUMA-to-NIC affinity**: On multi-GPU nodes (e.g., 4 or 8 GPUs with 1 NIC per NUMA domain), binding a rank to GPU 0 while its CPU threads sit on Socket 1 forces every control call and PCIe transfer across the inter-socket UPI/Infinity Fabric link.
3. **Derived MPI datatypes on GPU memory**: While modern Open MPI 5.x/MPICH support GPU-aware derived datatypes, non-contiguous 3D subarrays with tiny inner strides still perform far slower than a single coalesced Kokkos device pack kernel into a contiguous 1D buffer.

## The fix

### 1. Downgrade to `MPI_THREAD_FUNNELED` (Unless Multi-Threaded MPI Is Proven Faster)

Call MPI only from the main thread outside parallel regions under `MPI_THREAD_FUNNELED` (if profiling proves multi-threaded packing overlap is needed, keep `MPI_THREAD_MULTIPLE` and use MPI-4 partitioned communication in `patterns/mpi-persistent-partitioned.md` to reduce per-message tag-queue contention):

```cpp
// BEFORE: Pays global thread-safety lock cost on every MPI call
MPI_Init_thread(&argc, &argv, MPI_THREAD_MULTIPLE, &provided);

// AFTER: Lowest overhead for MPI+Kokkos / MPI+OpenMP where main thread drives MPI
int provided = 0;
MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED, &provided);
if (provided < MPI_THREAD_FUNNELED) {
  MPI_Abort(MPI_COMM_WORLD, 1);
}
```

### 2. Enforce 1-Rank-Per-GPU (or GCD) + NUMA-Local CPU & NIC Binding

- Match MPI ranks per node to physical GPUs/GCDs (e.g., 4 ranks/node on a 4-GPU node; 8 ranks/node on a 4×2-GCD node).
- Use Slurm/PBS GPU-binding flags (`--gpus-per-task=1 --gpu-bind=closest --cpu-bind=cores` or a rank-wrapper script setting `CUDA_VISIBLE_DEVICES`/`ROCR_VISIBLE_DEVICES` and `OMP_PROC_BIND=spread`, `OMP_PLACES=threads`).
- Verify `Kokkos::initialize` picks the bound local device (`library/mpi-gpu-aware.md`).

### 3. Replace GPU `MPI_Type_create_subarray` with Coalesced Kokkos Pack/Unpack Kernels

Instead of handing a strided 3D `MPI_Type_create_subarray` over a device `View` directly to `MPI_Isend`:
- Launch one coalesced `Kokkos::parallel_for` (`patterns/kokkos-view-layout.md`) to pack the halo slab into a contiguous 1D `Kokkos::View<double*>`, call `exec_halo.fence()`, and pass `MPI_DOUBLE` with a contiguous count to GPU-aware MPI (`patterns/mpi-gpu-aware-staging.md`).

## Verification

- **Affinity audit**: Print `(hostname, global_rank, local_rank, assigned_gpu, numa_node, omp_threads)` once at startup across all ranks and verify 1:1 GPU-to-rank mapping with zero collisions.
- **Bandwidth check**: Confirm inter-node `osu_bw -d cuda D D` (or `-d rocm`) achieves expected NIC line rate with the exact Slurm/PBS binding flags used in production.
- **Profiling**: Re-run `perf report` / `nsys --trace=mpi` to confirm MPI internal mutex locks and slow datatype pack overheads disappear.
- **Numerical**: Strictly **`0 ULP`** (B4B-preserving; `library/fp-repro-checks.md`).

## Presenting this to the user

Report:
1. Thread level change (`MPI_THREAD_MULTIPLE` -> `MPI_THREAD_FUNNELED`), launcher/NUMA/GPU affinity fixes, or GPU datatype -> Kokkos pack kernel replacement.
2. Verified rank-to-GPU-to-NIC mapping table and `osu_bw` sanity result.
3. Before/after MPI wall time and `0 ULP` verification.
