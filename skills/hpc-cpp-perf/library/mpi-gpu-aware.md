# Library: GPU-Aware MPI, Profiling & Runtime Verification

Reference module for all `mpi-*` patterns when running distributed **MPI + Kokkos** or **MPI + C++** workloads on RDHPCS, WCOSS2, or leadership GPU clusters.

## 1. GPU-Aware MPI Runtime & Build Requirements

Passing a device pointer (`d_view.data()`) directly to MPI avoids explicit host staging and enables NVLink/xGMI P2P IPC (intra-node) and GPUDirect RDMA / ROCm RDMA (inter-node). Each MPI stack requires explicit enablement:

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

## 2. Rank-to-GPU Binding & Kokkos Initialization

Always initialize MPI **before** Kokkos, bind 1 MPI rank per GPU/GCD using local rank, and finalize Kokkos **before** `MPI_Finalize()`:

```cpp
#include <Kokkos_Core.hpp>
#include <mpi.h>

int main(int argc, char* argv[]) {
  int provided = 0;
  MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED, &provided);

  // Determine node-local rank for deterministic GPU/GCD binding
  MPI_Comm local_comm;
  MPI_Comm_split_type(MPI_COMM_WORLD, MPI_COMM_TYPE_SHARED, 0, MPI_INFO_NULL, &local_comm);
  int local_rank = 0;
  MPI_Comm_rank(local_comm, &local_rank);
  MPI_Comm_free(&local_comm);

  Kokkos::InitializationSettings settings;
  // Kokkos automatically uses local_rank % num_devices when device_id is unset,
  // or bind explicitly when Slurm/PBS does not isolate CUDA_VISIBLE_DEVICES:
  // settings.set_device_id(local_rank % num_gpus_per_node);

  Kokkos::initialize(settings);
  {
    // All Kokkos::View objects MUST live inside this scope so they destruct before Kokkos::finalize()!
  }
  Kokkos::finalize();
  MPI_Finalize();
  return 0;
}
```

## 3. Tracing MPI + GPU Workloads with Nsight Systems (`nsys`)

Capture CUDA/GPU kernels, NVTX ranges, OS runtime, and MPI calls in one synchronized timeline (specify `--mpi-impl=openmpi` or `--mpi-impl=mpich`, which also covers Cray MPICH and Intel MPI):

```bash
# Profile every rank into its own report (or wrap only rank 0 + 1 for large runs)
srun -n 8 nsys profile \
  --trace=cuda,nvtx,osrt,mpi \
  --mpi-impl=mpich \
  --force-overwrite=true \
  -o reports/run_rank%q{SLURM_PROCID} \
  ./build_cuda/model_exe

# Export machine-readable MPI + GPU summary JSON
nsys stats --report mpi_event_sum --report cuda_gpu_kern_sum:base \
  --report cuda_gpu_mem_time_sum --format json \
  --output reports/run_rank0 reports/run_rank0.nsys-rep
```

*(For >64 ranks, wrap only a small subset of ranks—e.g., rank 0, an interior rank, and a slow boundary rank—using a tiny launcher script checking `$SLURM_PROCID` / `$PMI_RANK` so trace I/O doesn't distort runtime.)*

## 4. Stream / Execution Space Fence Rule

MPI calls execute on the CPU control path and **do not know about asynchronous GPU streams** (unless experimental stream-triggered MPI extensions are used). Therefore:
- **Before `MPI_Isend` / `MPI_Allreduce` on a device `View`**: Call `exec.fence()` on the execution-space instance that packed/produced the buffer.
- **After `MPI_Waitall` completes**: Launch the unpack kernel on the desired execution-space instance (the host wait already guarantees the receive buffer is ready).

## 5. Quick MPI Correctness & Deadlock Triage (Before Tuning Performance)

Rule out correctness bugs before chasing performance bottlenecks:

| Symptom | Likely Root Cause | Immediate Check / Fix |
| :--- | :--- | :--- |
| Nonzero ULP / stale halo values only on GPU-aware runs | Missing `exec_halo.fence()` before `MPI_Isend` on a device `View` | Fence the packing execution-space instance before calling MPI |
| `MPI_ERR_TRUNCATE` at `MPI_Waitall` | Receive buffer count smaller than sender's packed count | Verify send/recv neighbor counts and field-packing order match symmetrically |
| Hang at small rank counts (2–4 ranks) | Symmetric blocking `MPI_Send` or mismatched tags/communicators | Switch to pre-posted `MPI_Irecv` + `MPI_Isend` and check `MPI_Status.MPI_TAG` |
| Intermittent crash/hang in OpenMP + MPI | Worker thread calling MPI (`MPI_Isend`, `MPI_Pready`) under `MPI_THREAD_FUNNELED` | Call MPI from main thread only, or initialize `MPI_THREAD_MULTIPLE` |
| 2×–4× lower `osu_bw` than cluster spec | Multiple ranks sharing GPU 0 or cross-NUMA NIC binding | Print `(rank, local_rank, gpu_id, numa_node)` at startup and fix Slurm/PBS binding |
