# Pattern: Host–Device Sync Traps & Async Communication Overlap

**Scope**: `[Kokkos Portable]` — Applies to CUDA, HIP, SYCL, OpenMP, and Serial backends.

## When to apply

- **GPU profiling signals (`nsys`)**:
  - `cuda_gpu_mem_time_sum` shows H2D/D2H transfers exceeding **25%** of total GPU runtime (fails `chiefport-mcp` Stage 6 PCIe threshold).
  - `nsys` timeline shows large idle gaps between GPU kernels, frequent `cudaDeviceSynchronize` calls inside timestep loops, or Unified Virtual Memory (UVM) page faults.
  - MPI halo exchanges (`MPI_Waitall`) sit strictly serialized with interior GPU kernel execution on the timeline.
- **Source code signals**:
  - `Kokkos::create_mirror_view_and_copy`, `Kokkos::deep_copy`, or `Kokkos::View` allocation/deallocation inside a timestep or iteration loop.
  - `Kokkos::parallel_reduce` returning directly into a host scalar inside a tight loop (triggers an implicit blocking fence on every call).
  - `Kokkos::fence()` called defensively after every `parallel_for` in the same execution space.

## Why this is slow

PCIe/NVLink host–device transfers are 10–50× slower than GPU HBM bandwidth, and every unnecessary `Kokkos::fence()` drains the GPU pipeline and exposes full CPU–GPU round-trip latency (~10–30 µs). In distributed MPI+Kokkos weather/ocean models, waiting for halo communication before launching interior kernels leaves the GPU idle during every network transfer.

## The fix

### 1. Hoist Allocations & Transfers Out of Loops (Use `DualView` / Persistent Device Buffers)

```cpp
// BEFORE: Allocates and copies H2D + D2H on every timestep!
for (int step = 0; step < nsteps; ++step) {
  auto d_q = Kokkos::create_mirror_view_and_copy(Kokkos::DefaultExecutionSpace{}, h_q);
  step_kernel(d_q);
  Kokkos::deep_copy(h_q, d_q); // stalls pipeline every step
}

// AFTER: Persistent device View (or DualView); transfer only at I/O / boundary steps
auto d_q = Kokkos::create_mirror_view_and_copy(Kokkos::DefaultExecutionSpace{}, h_q);
for (int step = 0; step < nsteps; ++step) {
  step_kernel(d_q); // queued asynchronously in-order on DefaultExecutionSpace
}
Kokkos::deep_copy(h_q, d_q);
```

### 2. Eliminate Unnecessary `Kokkos::fence()` & Blocking Host-Scalar Reductions

- Kernels submitted to the **same** execution space instance already execute in order—delete redundant `Kokkos::fence()` calls between consecutive kernels.
- If a reduction result is only consumed on the device (e.g., normalizing a field or accumulating a step diagnostic), pass a 0D device `Kokkos::View<double>` as the reduction target instead of a host `double&` so the reduction stays asynchronous!

### 3. Overlap MPI Halo Communication with Interior Compute (Execution Space Instances)

*(For full multi-node MPI patterns—including GPU-aware device packing, pre-posted receives, message aggregation, and MPI-4 persistent/partitioned comms—see `patterns/mpi-gpu-aware-staging.md`, `patterns/mpi-halo-overlap.md`, and `patterns/mpi-persistent-partitioned.md`.)*

```cpp
// Create two independent execution space instances (guard for Serial / 1-thread OpenMP)
using ExecSpace = Kokkos::DefaultExecutionSpace;
ExecSpace default_exec{};
ExecSpace exec_halo = default_exec, exec_interior = default_exec;
if (default_exec.concurrency() >= 2) {
  // Use Kokkos::Experimental::partition_space (or Kokkos::partition_space in 4.x/5.x)
  auto spaces = Kokkos::Experimental::partition_space(default_exec, 1, 1);
  exec_halo = spaces[0];
  exec_interior = spaces[1];
}

// 1. Pre-post receives, pack halos on exec_halo, fence ONLY exec_halo, then send
MPI_Irecv(...);
pack_halos(exec_halo, d_field, d_send_buf);
exec_halo.fence(); // Wait ONLY for halo pack, not interior!
MPI_Isend(...);

// 2. While MPI is in flight, compute independent interior grid points on exec_interior
compute_interior(exec_interior, d_field);

// 3. Complete MPI, unpack halos, compute boundary zone, and join
MPI_Waitall(...);
unpack_and_compute_boundary(exec_halo, d_field, d_recv_buf);
exec_halo.fence();
exec_interior.fence();
```

## Verification

- **GPU timeline (`nsys`)**: Re-run `nsys profile --trace=cuda,nvtx,osrt` and export `cuda_gpu_kern_sum:base` + `cuda_gpu_mem_time_sum` JSON (`../../nsight/references/chiefport-workflow.md`). Verify:
  - PCIe H2D/D2H share drops below **25%** (ideally `<5%` inside compute loops).
  - Interior kernels overlap with MPI calls on the timeline, and spurious `cudaDeviceSynchronize` calls disappear.
- **Numerical**: Strictly **B4B-preserving (`0 ULP`)**—any difference indicates a missing dependency fence or race condition between `exec_halo` and `exec_interior`!

## Presenting this to the user

Report:
1. Specific sync/copy traps removed (redundant `fence()`, loop-interior `deep_copy`, host-scalar reduction, or serialized MPI).
2. Before/after `cuda_gpu_mem_time_sum` percentage and end-to-end timestep wall-clock speedup.
3. Confirmation of `0 ULP` verification across CPU (`OpenMP`) and GPU (`CUDA`/`HIP`/`SYCL`).
