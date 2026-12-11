# Pattern: GPU-Aware MPI & Device-Side Halo Packing

**Scope**: `[MPI + GPU]` — Applies to multi-GPU OpenACC / OpenMP-target clusters (with a compile-time or runtime fallback for non-GPU-aware stacks and CPU builds).

## When to apply

- **MPI / GPU profiling signals (`nsys --trace=cuda,nvtx,osrt,mpi`, incl. `-Minfo=accel`)**:
  - Timeline shows explicit H2D/D2H copies (`!$acc update self/host`) immediately before `MPI_Isend` and immediately after `MPI_Waitall`.
  - `cuda_gpu_mem_time_sum` shows halo transfers consuming a large share of step time while NIC and GPU sit partially idle.
- **Source code signals**:
  - Halo exchange packs on device, copies to host (`update self`), calls MPI on the host array, copies back (`update device`) every timestep.
  - Device buffer passed to MPI **without** first waiting the async queue that produced it (silent race condition - completion of the kernel *launch* is not completion of the kernel!).

## Why this is slow

Host-staged GPU communication forces every boundary message across the PCIe bus **twice per transfer** (Sender GPU -> Sender Host RAM -> NIC -> Receiver Host RAM -> Receiver GPU) and ties up host memory bandwidth. With **GPU-aware MPI** (GPUDirect RDMA / ROCm RDMA inter-node, NVLink/xGMI P2P IPC intra-node), the NIC or peer GPU reads directly from device HBM - cutting halo latency and eliminating host bounce buffers.

## The fix

1. **Pack and unpack non-contiguous halo faces on the device** into contiguous 1D device buffers with Fortran loops (never hand strided `MPI_Type_create_subarray` sections on device memory - see `patterns/mpi-thread-safety-and-placement.md`).
2. **Wait ONLY the producing async queue** before exposing the device pointer to MPI.
3. **Provide a clean switch** so CPU builds and non-GPU-aware testbeds still run (shown as a runtime logical here; a preprocessor switch works identically):

```fortran
subroutine exchange_halo(sendbuf, recvbuf, count, peer, tag, comm, gpu_aware)
  use mpi_f08
  real(real64), intent(inout) :: sendbuf(:), recvbuf(:)
  integer, intent(in) :: count, peer, tag
  type(MPI_Comm), intent(in) :: comm
  logical, intent(in) :: gpu_aware
  type(MPI_Request) :: reqs(2)
  integer :: ierr

#ifdef _OPENACC
  if (gpu_aware) then
    !$acc wait(1)                                    ! pack kernel finished writing sendbuf
    !$acc host_data use_device_ptr(sendbuf, recvbuf) ! MPI receives device addresses
    call MPI_Irecv(recvbuf, count, MPI_DOUBLE_PRECISION, peer, tag, comm, reqs(1), ierr)
    call MPI_Isend(sendbuf, count, MPI_DOUBLE_PRECISION, peer, tag, comm, reqs(2), ierr)
    !$acc end host_data
  else
    !$acc update self(sendbuf, recvbuf)              ! host-staged fallback
    call MPI_Irecv(recvbuf, count, MPI_DOUBLE_PRECISION, peer, tag, comm, reqs(1), ierr)
    call MPI_Isend(sendbuf, count, MPI_DOUBLE_PRECISION, peer, tag, comm, reqs(2), ierr)
    !$acc update device(recvbuf)
  end if
#else
  call MPI_Irecv(recvbuf, count, MPI_DOUBLE_PRECISION, peer, tag, comm, reqs(1), ierr)
  call MPI_Isend(sendbuf, count, MPI_DOUBLE_PRECISION, peer, tag, comm, reqs(2), ierr)
#endif
  call MPI_Waitall(2, reqs, MPI_STATUSES_IGNORE, ierr)
end subroutine
```

OpenMP target equivalent: replace `host_data use_device_ptr` with `!$omp target data use_device_addr(sendbuf, recvbuf)`, and ensure the producing `nowait` target region has been waited (task dependency) before entering it.

- **Pinned host memory for fallback**: if host staging must be used on a non-GPU-aware system, allocate host buffers as pinned/page-locked memory where the runtime supports it so `update` copies run at full PCIe DMA rate.
- **Runtime environment check**: ensure `MPICH_GPU_SUPPORT_ENABLED=1` (Cray MPICH) or UCX CUDA/ROCm transports (Open MPI 5.x) are active (`library/mpi-gpu-aware.md`).

## Verification

- **Data integrity (CRITICAL)**: MPI completion does not prove GPU-aware pointers were handled cleanly. Run an end-to-end multi-rank halo test verifying **`0 ULP` (bit-for-bit identical)** output between the GPU-aware path and the host-staged/CPU reference (`library/fp-repro-checks.md`).
- **OSU baseline check**: Run `osu_bw -d cuda D D` (or `-d rocm`) across 2 nodes to confirm near-wire-rate inter-node bandwidth before attributing issues to application code.
- **Timeline (`nsys --trace=cuda,nvtx,osrt,mpi`)**: Confirm explicit halo `update`/memcpy calls vanish and total halo exchange duration drops.

## Presenting this to the user

Report:
1. MPI stack & GPU-aware flags verified (e.g., Cray MPICH `MPICH_GPU_SUPPORT_ENABLED=1` or Open MPI + UCX), and the binding in use (`mpi_f08`).
2. Elimination of host-staging `update` calls and placement of the queue wait.
3. Before/after `nsys` halo duration, multi-node strong-scaling gain, and `0 ULP` verification against host-staged/CPU runs.
