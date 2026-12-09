# Pattern: GPU-Aware MPI & Device-Side Halo Packing

**Scope**: `[MPI + Kokkos]` — Applies to multi-GPU CUDA, HIP, and SYCL clusters (with compile-time fallback for non-GPU-aware stacks and CPU backends).

## When to apply

- **MPI / GPU profiling signals (`nsys --trace=cuda,nvtx,osrt,mpi`)**:
  - Timeline shows explicit `cudaMemcpyDtoH` (`Kokkos::deep_copy`) immediately before `MPI_Isend` and `cudaMemcpyHtoD` immediately after `MPI_Waitall`.
  - `cuda_gpu_mem_time_sum` shows halo D2H/H2D transfers consuming a large share of step time while the NIC and GPU sit partially idle.
- **Source code signals**:
  - Halo exchange packs on the GPU into a device `View`, copies to a `HostMirror`, calls MPI on `h_buf.data()`, and copies back to device on every timestep.
  - Device `View.data()` is passed directly to `MPI_Isend` **without** first fencing the execution space instance that packed it (silent race condition!).

## Why this is slow

Host-staged GPU communication forces every boundary message across the PCIe bus **twice per transfer** (Sender GPU -> Sender Host RAM -> NIC -> Receiver Host RAM -> Receiver GPU) and ties up host memory bandwidth. With **GPU-aware MPI** (GPUDirect RDMA / ROCm RDMA inter-node, NVLink/xGMI P2P IPC intra-node), the NIC or peer GPU reads directly from device HBM—cutting end-to-end halo latency and eliminating host bounce buffers.

## The fix

1. **Pack and unpack non-contiguous 3D halo faces on the GPU** into contiguous 1D device `View` buffers (never pass strided `MPI_Type_create_subarray` on device memory; see `patterns/mpi-thread-safety-and-placement.md`).
2. **Fence ONLY the packing execution space instance** before calling MPI on device pointers.
3. **Provide a clean compile-time/runtime switch (`OMD_GPU_AWARE_MPI`)** so CPU builds and non-GPU-aware testbeds still compile and run cleanly:

```cpp
#include <Kokkos_Core.hpp>
#include <mpi.h>

template <class ExecSpace>
void exchange_halo_buffer(
    const ExecSpace& exec_halo,
    Kokkos::View<double*, typename ExecSpace::memory_space> d_send,
    Kokkos::View<double*, typename ExecSpace::memory_space> d_recv,
    typename Kokkos::View<double*, typename ExecSpace::memory_space>::HostMirror h_send,
    typename Kokkos::View<double*, typename ExecSpace::memory_space>::HostMirror h_recv,
    int peer_rank, int tag, MPI_Comm comm) {

  const int count = static_cast<int>(d_send.extent(0));

#if defined(OMD_GPU_AWARE_MPI)
  // Device pointer path: fence ONLY exec_halo so packed data is visible to NIC/IPC
  exec_halo.fence();
  MPI_Request reqs[2];
  MPI_Irecv(d_recv.data(), count, MPI_DOUBLE, peer_rank, tag, comm, &reqs[0]);
  MPI_Isend(d_send.data(), count, MPI_DOUBLE, peer_rank, tag, comm, &reqs[1]);
  MPI_Waitall(2, reqs, MPI_STATUSES_IGNORE);
#else
  // Portable host-staged fallback (uses pinned host mirror when possible)
  Kokkos::deep_copy(exec_halo, h_send, d_send);
  exec_halo.fence();
  MPI_Request reqs[2];
  MPI_Irecv(h_recv.data(), count, MPI_DOUBLE, peer_rank, tag, comm, &reqs[0]);
  MPI_Isend(h_send.data(), count, MPI_DOUBLE, peer_rank, tag, comm, &reqs[1]);
  MPI_Waitall(2, reqs, MPI_STATUSES_IGNORE);
  Kokkos::deep_copy(exec_halo, d_recv, h_recv);
#endif
}
```

- **Pinned host memory for fallback**: If host staging must be used on a non-GPU-aware system, allocate `h_send`/`h_recv` in `Kokkos::CudaHostPinnedSpace` / `Kokkos::HIPHostPinnedSpace` (or `Kokkos::SharedHostPinnedSpace`) so async `deep_copy` runs at full PCIe DMA rate instead of pageable staging.
- **Runtime environment check**: Ensure `MPICH_GPU_SUPPORT_ENABLED=1` (Cray MPICH) or UCX CUDA/ROCm transports (Open MPI 5.x) are active (`library/mpi-gpu-aware.md`).

## Verification

- **Data integrity (CRITICAL)**: As documented in `library/mpi-gpu-aware.md`, MPI completion does not prove GPU-aware pointers were handled cleanly. Run an end-to-end multi-rank halo test verifying **`0 ULP` (bit-for-bit identical)** output between `OMD_GPU_AWARE_MPI=ON` and the host-staged / CPU `OpenMP` reference (`library/fp-repro-checks.md`).
- **OSU baseline check**: Run `osu_bw -d cuda D D` (or `-d rocm`) across 2 nodes to confirm near-wire-rate inter-node bandwidth before attributing issues to application code.
- **Timeline (`nsys --trace=cuda,nvtx,osrt,mpi`)**: Confirm explicit halo D2H/H2D `cudaMemcpy` calls vanish and total halo exchange duration drops.

## Presenting this to the user

Report:
1. MPI stack & GPU-aware flags verified (e.g., Cray MPICH `MPICH_GPU_SUPPORT_ENABLED=1` or Open MPI + UCX).
2. Elimination of host-staging `deep_copy` calls and placement of `exec_halo.fence()`.
3. Before/after `nsys` halo duration, multi-node strong-scaling gain, and `0 ULP` verification against host-staged/CPU runs.
