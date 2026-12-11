# Pattern: Structured Multi-Block & Unstructured Mesh Halo Optimization

**Scope**: `[MPI + Kokkos]` — General guidelines for domain-decomposed PDE solvers using **structured multi-block / cubed-sphere / curvilinear grids** or **unstructured / graph-partitioned meshes** on CPU and GPU clusters.

## When to apply

- **Structured Multi-Block / Curvilinear Grid signals**:
  - `nsys --trace=mpi` or Score-P shows back-to-back single-field blocking halo updates (updating each prognostic variable one by one instead of batching).
  - GPU-resident fields are copied to the host just to run legacy CPU-side halo exchange routines, then copied back to the device.
  - High halo latency at multi-block face seams, coordinate-rotation boundaries, or multi-way tile corners.
- **Unstructured / Graph-Partitioned Mesh signals**:
  - `nsys` / `ncu` shows slow, uncoalesced GPU pack/unpack kernels traversing irregular indirect gather/scatter index lists (`send_idx`/`recv_idx`).
  - Separate halo exchange calls per field or per tracer instead of grouped neighbor buffers.
  - Serialized halo waits when halo-independent interior elements could overlap with `MPI_Isend`/`MPI_Irecv`, or load skew between heterogeneous rank roles (e.g., GPU dynamics ranks vs. CPU physics/radiation ranks).

## Why this is slow

- **Structured Multi-Block Grids**: Subdomains share cardinal edges, multi-way corners, and sometimes **block-boundary coordinate transformations** (e.g., vector components `(u, v)` swapping or flipping sign across face seams). Updating one field at a time multiplies MPI latency by `n_fields`, and staging GPU fields through host buffers adds two unnecessary PCIe crossings per exchange.
- **Unstructured Meshes**: Graph-partitioned (e.g., METIS/ParMETIS) boundary elements are **non-contiguous** in horizontal index space, requiring indirect gather/scatter index arrays. On GPUs, assigning one thread per boundary element and looping serially over vertical/inner levels causes severe uncoalesced global memory accesses.
- **Static Topologies**: In both grid families, neighbor connectivity is typically fixed for the entire simulation—recreating MPI requests every substep wastes CPU setup overhead.

## The fix

### Part A: Structured Multi-Block / Curvilinear Grids

1. **Batch Multi-Field Updates**: Combine all variables needed at the same synchronization point into a single neighbor exchange (or use split-phase `start` / `complete` APIs to overlap with interior work).
2. **Pack Coalesced Slabs & Apply Seam Rotations On-Device**: Pack all fields for each face/edge (and corner) into one contiguous device buffer per peer, apply any face-seam vector rotations **inside the device unpack kernel**, fence only `exec_halo`, and transfer via GPU-aware MPI (`patterns/mpi-gpu-aware-staging.md`):

```cpp
// Coalesced Kokkos pack for a LayoutLeft (i, j, k) multi-block halo slab across multiple fields
Kokkos::parallel_for("pack_east_halo",
  Kokkos::MDRangePolicy<ExecSpace, Kokkos::Rank<3, Kokkos::Iterate::Left, Kokkos::Iterate::Left>>(
      exec_halo, {0, 0, 0}, {nhalo, nj, nk}),
  KOKKOS_LAMBDA(const int hi, const int j, const int k) {
    const int i_src = i_end - nhalo + hi;
    const std::size_t idx = hi + nhalo * (j + nj * k);
    // LayoutLeft pack buffer: unit-stride idx in dim 0 -> coalesced GPU warp stores
    buf(idx, 0) = field_a(i_src, j, k);
    buf(idx, 1) = field_b(i_src, j, k);
    buf(idx, 2) = field_c(i_src, j, k);
  });
```

### Part B: Unstructured / Graph-Partitioned Meshes

1. **Coalesce Indirect Gather/Scatter Along the Contiguous Inner Axis (`LayoutLeft`)**: When 3D/columnar unstructured fields are stored `(n_levels, n_elements)` (unit stride in `k`), map `TeamPolicy` leagues to boundary elements in `send_idx` and `TeamThreadRange` / `ThreadVectorRange` to `k` so every warp reads contiguous columns:

```cpp
// Coalesced indirect halo pack for (n_levels, n_elements) LayoutLeft unstructured mesh
using Policy = Kokkos::TeamPolicy<ExecSpace>;
using Member = Policy::member_type;

Kokkos::parallel_for("pack_unstructured_halo", Policy(exec_halo, n_send, Kokkos::AUTO),
  KOKKOS_LAMBDA(const Member& team) {
    const int m    = team.league_rank();
    const int elem = send_idx(m); // Indirect horizontal index from graph partition
    Kokkos::parallel_for(Kokkos::TeamThreadRange(team, n_levels), [&](const int k) {
      // Contiguous stride-1 reads in k -> full GPU warp coalescing + CPU SIMD!
      send_buf(k, 0, m) = field_a(k, elem);
      send_buf(k, 1, m) = field_b(k, elem);
      send_buf(k, 2, m) = field_c(k, elem);
    });
  });
```

2. **Group Fields & Bind Persistent Requests**: Pack all substep fields into one contiguous buffer per neighbor and bind static neighbor buffers to **MPI Persistent Requests** (`MPI_Send_init`/`MPI_Recv_init`, `patterns/mpi-persistent-partitioned.md`).
3. **Reorder Interior vs. Boundary Elements at Init**: Partition owned elements `[0, n_owned)` into `[0, n_interior)` (stencils independent of ghost/halo elements) and `[n_interior, n_owned)` (halo-dependent boundary elements). Launch `compute_interior` on `exec_interior` while halo MPI is in flight (`patterns/mpi-halo-overlap.md`).
4. **Heterogeneous Rank Roles**: When splitting GPU compute ranks and CPU auxiliary/physics ranks within the same job, isolate intracommunicators, enforce 1-rank-per-GPU binding for GPU ranks (`patterns/mpi-thread-safety-and-placement.md`), and profile inter-role transfer stalls separately.

## Verification

- **Numerical (CRITICAL — B4B-Preserving)**: Halo exchanges and face-seam vector rotations are pure data movement + sign/swap permutations. Assert **`0 ULP` (bit-for-bit identical)** output across single-field vs. batched, host-staged vs. GPU-aware, and across block seams, corners, and unstructured partition boundaries (`library/fp-repro-checks.md`).
- **Profiling (`nsys --trace=cuda,nvtx,osrt,mpi` & `ncu`)**: Confirm pack/unpack kernels achieve coalesced DRAM throughput (`ncu`), message count drops by `n_fields`, and `compute_interior` overlaps `MPI_Waitall`.

## Presenting this to the user

Report:
1. Grid topology class addressed (structured multi-block/curvilinear vs. unstructured graph-partitioned).
2. Before/after halo message count, `ncu` pack-kernel bandwidth, and `nsys` overlap fraction.
3. Confirmation of `0 ULP` bit-for-bit identity across block seams/corners or partition boundaries.
