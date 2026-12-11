# Library: GPU-Aware MPI, Profiling & Runtime Verification (Fortran)

Reference module for all `mpi-*` patterns when running distributed **MPI + OpenACC/OpenMP-target** or **MPI + host Fortran** workloads on RDHPCS, WCOSS2, or leadership GPU clusters.

## 1. GPU-Aware MPI Runtime & Build Requirements

Passing a device pointer directly to MPI avoids explicit host staging and enables NVLink/xGMI P2P IPC (intra-node) and GPUDirect RDMA / ROCm RDMA (inter-node). Each MPI stack requires explicit enablement:

| MPI Implementation | Enable GPU-Aware Runtime / Build | Collective Acceleration |
| :--- | :--- | :--- |
| **Cray MPICH** (HPE Slingshot) | `export MPICH_GPU_SUPPORT_ENABLED=1` (link `craype-accel-nvidia*` or `craype-accel-amd-*` + GTL library) | Cray MPICH GPU-aware collectives (check `MPICH_GPU_ALLREDUCE_USE_KERNEL`) |
| **Open MPI 5.x** (InfiniBand / UCX) | Built `--with-ucx --with-cuda` or `--with-rocm`; run with `--mca pml ucx` (`UCX_TLS=rc,sm,self,cuda_copy,cuda_ipc,gdr_copy` or `rocm_copy,rocm_ipc`) | Open MPI + **UCC** (`--mca coll_ucc_enable 1`) for GPU-offloaded collectives |
| **MPICH 4.x** (CH4/UCX or OFI) | Built `--with-device=ch4:ucx --with-cuda=...` (or `--with-hip=...`) | UCX / UCC integration |
| **MVAPICH2-GDR** | `export MV2_USE_CUDA=1` (or `MV2_USE_GDRCOPY=1`) | GDR-accelerated collectives |

> **Verification Mandatory**: Successful MPI completion does **not** guarantee GPU-aware MPI worked without silent corruption or hidden host fallback! Always validate on a new cluster using OSU Micro-Benchmarks **and** a data-integrity test:
> ```bash
> # Inter-node device-to-device bandwidth sanity check (CUDA or ROCm)
> srun -N 2 --ntasks-per-node=1 osu_bw -d cuda D D
> srun -N 2 --ntasks-per-node=1 osu_allreduce -d cuda
> ```

## 2. Fortran Binding Discipline (`mpi_f08` vs `mpif.h`)

- Prefer the modern `mpi_f08` module: typed handles (`type(MPI_Request)`, `type(MPI_Status)`, `type(MPI_Comm)`) catch mismatched collectives at compile time and return `integer` error codes (`ierr`) you must check.
- Legacy `mpif.h` integer handles still work but hide type errors; never mix bindings in one routine. Record the project's binding in the build log - several triage steps below differ by binding.
- MPI derived datatypes built from Fortran arrays (`MPI_Type_create_subarray(ndims, sizes, subsizes, starts, order, ...)`) take dimension arrays whose interpretation depends on the `order` argument (`MPI_ORDER_FORTRAN` vs `MPI_ORDER_C`) - a call transliterated from a C example (sizes listed in C order, or order flag assumed) silently describes the transposed shape while still "working" on square subdomains. Verify with an asymmetric 2-rank test (different sizes per dimension, element-by-element compare) before trusting a ported C halo routine - see `patterns/mpi-thread-safety-and-placement.md`. The same verify-first rule applies to MPI-4 partitioned bindings, whose `mpi_f08` signatures vary by stack (`patterns/mpi-persistent-partitioned.md`).

## 3. Rank-to-GPU Binding & Initialization Order (Fortran)

Always initialize MPI **before** the accelerator runtime touches devices, bind 1 MPI rank per GPU/GCD using node-local rank, and finalize in reverse order:

```fortran
use mpi_f08
use iso_fortran_env, only : error_unit
integer :: provided, local_rank, ierr
type(MPI_Comm) :: local_comm
logical :: has_acc

call MPI_Init_thread(MPI_THREAD_FUNNELED, provided, ierr)
if (ierr /= MPI_SUCCESS .or. provided < MPI_THREAD_FUNNELED) then
  write(error_unit,'(A)') 'FATAL: MPI_THREAD_FUNNELED not provided'
  stop 1
end if

call MPI_Comm_split_type(MPI_COMM_WORLD, MPI_COMM_TYPE_SHARED, 0, &
                         MPI_INFO_NULL, local_comm, ierr)
call MPI_Comm_rank(local_comm, local_rank, ierr)
call MPI_Comm_free(local_comm, ierr)

! Bind this rank to its node-local GPU before first offload directive:
has_acc = ... ! project helper: device index = mod(local_rank, devices_per_node)
! OpenACC: call acc_set_device_num(dev, acc_device_nvidia)  (needs acc lib / OpenACC module)
! OpenMP target: the runtime picks via OMP_TARGET_DEVICES / device clause; do not hardcode 0 for every rank

! ... all device-resident arrays live inside the program scope ...

call MPI_Finalize(ierr)
```

## 4. Tracing MPI + GPU Workloads with Nsight Systems (`nsys`)

Capture CUDA/GPU kernels, NVTX ranges, OS runtime, and MPI calls in one synchronized timeline (specify `--mpi-impl=openmpi` or `--mpi-impl=mpich`, which also covers Cray MPICH and Intel MPI):

```bash
# Profile every rank into its own report (or wrap only rank 0 + 1 for large runs)
srun -n 8 nsys profile \
  --trace=cuda,nvtx,osrt,mpi \
  --mpi-impl=mpich \
  --force-overwrite=true \
  -o reports/run_rank%q{SLURM_PROCID} \
  ./build_gnu/model_exe

# Export machine-readable MPI + GPU summary JSON
nsys stats --report mpi_event_sum --report cuda_gpu_kern_sum:base \
  --report cuda_gpu_mem_time_sum --format json \
  --output reports/run_rank0 reports/run_rank0.nsys-rep
```

*(For >64 ranks, wrap only a small subset of ranks - e.g., rank 0, an interior rank, and a slow boundary rank - using a tiny launcher script checking `$SLURM_PROCID` / `$PMI_RANK` so trace I/O doesn't distort runtime.)*

## 5. Async-Queue Completion Rule (the Fortran `fence()`)

Host MPI calls know nothing about OpenACC async queues or OpenMP target `nowait` tasks. Therefore:

- **Before MPI reads a device buffer** produced by an async kernel: complete that queue (`call acc_wait(queue)` / `!$acc wait(queue)`, or make the producing `!$omp target ... nowait` region waited via `taskwait`/dependency) - then expose the device address (`!$acc host_data use_device_ptr(buf)` / `!$omp target data use_device_addr(buf)`) and call MPI inside that region.
- **After `MPI_Waitall`**: the receive buffer is safe to consume; launch unpack kernels on the queue you intend to order them on.
- Default streams/queues are synchronous in effect (a following kernel waits); the rule bites exactly when someone added `async(...)`/`nowait` for overlap - which is also when the speedup is real. Never "fix" a race by deleting the async clause globally; fence only the producing queue (see `patterns/mpi-gpu-aware-staging.md`).

## 6. Quick MPI Correctness & Deadlock Triage (Before Tuning Performance)

Rule out correctness bugs before chasing performance bottlenecks:

| Symptom | Likely Root Cause | Immediate Check / Fix |
| :--- | :--- | :--- |
| Nonzero ULP / stale halo values only on GPU-aware runs | Async kernel still writing the send buffer when MPI read it | Wait the producing queue before `host_data use_device_ptr` (`library/mpi-gpu-aware.md` section 5) |
| `MPI_ERR_TRUNCATE` at `MPI_Waitall` | Receive buffer count smaller than sender's packed count | Verify send/recv neighbor counts and field-packing order match symmetrically (mind Fortran dimension order in derived datatypes) |
| Hang at small rank counts (2-4 ranks) | Symmetric blocking `MPI_Send` or mismatched tags/communicators (`mpi_f08` typed handles make tag audits easier) | Switch to pre-posted `MPI_Irecv` + `MPI_Isend` and check `status%MPI_TAG` |
| Intermittent crash/hang in OpenMP + MPI | Worker thread calling MPI inside `!$omp parallel` under `MPI_THREAD_FUNNELED` | Call MPI from the master thread outside parallel regions, or initialize `MPI_THREAD_MULTIPLE` |
| 2x-4x lower `osu_bw` than cluster spec | Multiple ranks sharing GPU 0 or cross-NUMA NIC binding (`acc_set_device_num` never called per rank) | Print `(rank, local_rank, gpu_id, numa_node)` at startup and fix Slurm/PBS binding |
