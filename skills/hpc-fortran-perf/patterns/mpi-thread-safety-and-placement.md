# Pattern: MPI Thread Safety, Rank/GPU Placement & Fortran Datatypes

**Scope**: `[MPI + GPU]` — Hybrid MPI+OpenMP and MPI+GPU (OpenACC/OpenMP target) runs on multi-socket / multi-GPU HPC nodes.

## When to apply

- **MPI / CPU profiling signals (`perf`, `nsys --trace=mpi`, CrayPAT)**:
  - High lock contention inside `libmpi` when running with `MPI_THREAD_MULTIPLE`.
  - Intra-/inter-node GPU bandwidth far below hardware spec (e.g., 50% of `osu_bw` peak) from multiple ranks colliding on GPU 0 or communicating across the wrong NUMA/PCIe root complex.
  - GPU-aware MPI halo calls crawl because non-contiguous `MPI_Type_create_subarray` over strided Fortran sections triggers hidden host-side pack/unpack inside MPI.
- **Source code signals**:
  - `MPI_Init_thread(..., MPI_THREAD_MULTIPLE, ...)` requested when only the master thread (outside OpenMP regions) actually calls MPI.
  - MPI calls placed inside `!$omp parallel` guarded by `!$omp critical`.
  - `MPI_Type_create_subarray` dimension arrays copied from a C example (wrong order for the Fortran binding - see below).

## Why this is slow

1. **`MPI_THREAD_MULTIPLE` overhead**: Forces internal mutex locking on every MPI call and progress poll, even when only one thread calls MPI.
2. **Wrong Rank-to-GPU / NUMA-to-NIC affinity**: On multi-GPU nodes (4-8 GPUs, ~1 NIC per NUMA domain), binding a rank to GPU 0 while its CPU threads sit on Socket 1 forces transfers across the inter-socket link.
3. **Derived MPI datatypes on strided sections**: Non-contiguous subarrays with tiny inner strides perform far slower than one coalesced Fortran pack loop into a contiguous buffer - and `MPI_Type_create_subarray` dimension arrays are interpreted according to the `order` argument, so a C-ported call (dimensions listed in C order) silently describes the transposed shape while running without errors on square subdomains.

## The fix

### 1. Downgrade to `MPI_THREAD_FUNNELED` (Unless Multi-Threaded MPI Is Proven Faster)

Call MPI only from the master thread outside parallel regions (if profiling proves multi-threaded packing overlap is needed, keep `MPI_THREAD_MULTIPLE` and use MPI-4 partitioned communication, `patterns/mpi-persistent-partitioned.md`):

```fortran
integer :: provided, ierr
call MPI_Init_thread(MPI_THREAD_FUNNELED, provided, ierr)
if (ierr /= MPI_SUCCESS .or. provided < MPI_THREAD_FUNNELED) then
  write(error_unit,'(A)') 'FATAL: MPI_THREAD_FUNNELED not provided'
  stop 1
end if
! MPI calls: master thread only, outside !$omp parallel regions.
```

### 2. Enforce 1-Rank-Per-GPU (or GCD) + NUMA-Local CPU & NIC Binding

- Match MPI ranks per node to physical GPUs/GCDs (4 ranks/node on a 4-GPU node; 8 on a 4x2-GCD node).
- Select the device from node-local rank before the first offload directive: OpenACC `use openacc; call acc_set_device_num(mod(local_rank, ndevs), acc_device_nvidia)`; OpenMP target via `OMP_TARGET_DEVICES` / the `device` clause - never leave every rank on device 0.
- Slurm/PBS: `--gpus-per-task=1 --gpu-bind=closest --cpu-bind=cores`, `OMP_PROC_BIND=spread`, `OMP_PLACES=threads` for the CPU side.
- Verify at startup with a one-time print of `(hostname, rank, local_rank, device, numa)` (see `library/mpi-gpu-aware.md`).

### 3. Replace Strided Fortran Subarrays with Coalesced Pack Loops

Instead of handing `MPI_Type_create_subarray` over a strided section to `MPI_Isend`:
- Run one coalesced Fortran pack loop (`patterns/mpi-mesh-halo-patterns.md`, first index innermost) into a contiguous 1D buffer, wait the producing queue, and pass `MPI_DOUBLE_PRECISION` with a contiguous count to GPU-aware MPI (`patterns/mpi-gpu-aware-staging.md`).
- If you do build subarrays in Fortran, **verify dimension order empirically**: asymmetric 2-rank test with different sizes per dimension, comparing received values element-by-element. Do not trust a transliterated C example (`library/mpi-gpu-aware.md` section 2).


## Verification

- **Affinity audit**: Print `(hostname, global_rank, local_rank, assigned_gpu, numa_node, omp_threads)` once at startup across all ranks; verify 1:1 GPU-to-rank mapping with zero collisions.
- **Bandwidth check**: Confirm `osu_bw -d cuda D D` (or `-d rocm`) achieves expected NIC line rate with the exact Slurm/PBS binding flags used in production.
- **Datatype check**: asymmetric-shape subarray test passes bit-for-bit (`0 ULP`) before any derived datatype enters production halo paths.
- **Profiling**: Re-run `perf report` / `nsys --trace=mpi` to confirm MPI internal mutex locks and slow datatype pack overheads disappear.
- **Numerical**: Strictly **`0 ULP`** (B4B-preserving; `library/fp-repro-checks.md`).

## Presenting this to the user

Report:
1. Thread level change (`MPI_THREAD_MULTIPLE` -> `MPI_THREAD_FUNNELED`), launcher/NUMA/GPU affinity fixes, or subarray -> Fortran pack loop replacement.
2. Verified rank-to-GPU-to-NIC mapping table and `osu_bw` sanity result.
3. Before/after MPI wall time and `0 ULP` verification.
