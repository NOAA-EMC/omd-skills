# Pattern: Non-Blocking Halo Overlap & Message Aggregation

**Scope**: `[MPI + Kokkos]` — Applies to stencil, finite-volume, and domain-decomposed PDE solvers on both CPU and GPU clusters.

## When to apply

- **MPI / GPU profiling signals (`nsys --trace=cuda,nvtx,osrt,mpi`, Score-P, IPM)**:
  - `MPI_Waitall` or `MPI_Sendrecv` sits strictly serialized with interior grid computation on the timeline (GPU/CPU idle during network wait).
  - High message count with tiny average message size (`< 4–8 KB`, e.g., sending each prognostic field `u, v, T, q` or each vertical level in a separate `MPI_Isend`).
  - Elevated unexpected-message queue time because senders call `MPI_Isend` before receivers post `MPI_Irecv`.
- **Source code signals**:
  - Blocking `MPI_Send`/`MPI_Recv`/`MPI_Sendrecv` inside timestep loops.
  - `MPI_Isend`/`MPI_Irecv` immediately followed by `MPI_Waitall` with zero overlapped computation in between.
  - Loop over `n_vars` or `n_levels` issuing separate MPI calls to the exact same neighbor rank.

## Why this is slow

1. **Latency bound (message fragmentation)**: Every MPI send pays a fixed software + NIC injection latency (~2–10 µs on CPU/GPU). Sending 10 separate 2 KB field halos to the same neighbor pays 10× the latency of sending one aggregated 20 KB buffer.
2. **Exposed communication**: Updating interior cells does not depend on ghost/halo cells from the current step. Running interior compute *after* `MPI_Waitall` leaves all compute resources idle while packets traverse the fabric.
3. **Unexpected messages**: Posting `MPI_Isend` before the peer posts `MPI_Irecv` forces MPI to allocate bounce buffers and copy data later on the receiver.

## The fix

Apply all three steps together: **(1) Aggregate multi-field halos per neighbor**, **(2) Pre-post `MPI_Irecv` before packing/sending**, and **(3) Overlap interior compute on a separate Kokkos execution space instance**:

```cpp
// Setup once: two independent execution space instances (guard for Serial / 1-thread CPU)
using ExecSpace = Kokkos::DefaultExecutionSpace;
ExecSpace default_exec{};
ExecSpace exec_halo = default_exec, exec_interior = default_exec;
if (default_exec.concurrency() >= 2) {
  auto spaces = Kokkos::Experimental::partition_space(default_exec, 1, 1);
  exec_halo = spaces[0];
  exec_interior = spaces[1];
}

// 1. Pre-post ALL non-blocking receives BEFORE packing or sending (avoids unexpected msgs)
for (int n = 0; n < n_neighbors; ++n) {
  MPI_Irecv(d_recv[n].data(), recv_cnt[n], MPI_DOUBLE,
            neighbors[n], tag, comm, &recv_reqs[n]);
}

// 2. Pack ALL fields for each neighbor into ONE contiguous device buffer per peer
pack_all_fields_halo(exec_halo, state_views, d_send);
exec_halo.fence(); // Wait ONLY for halo packing; interior stream stays independent

// 3. Launch ALL aggregated non-blocking sends
for (int n = 0; n < n_neighbors; ++n) {
  MPI_Isend(d_send[n].data(), send_cnt[n], MPI_DOUBLE,
            neighbors[n], tag, comm, &send_reqs[n]);
}

// 4. Overlap: compute halo-independent INTERIOR domain while MPI is in flight!
compute_interior_stencil(exec_interior, state_views);

// 5. Complete MPI receives, unpack, and compute boundary ring on exec_halo
MPI_Waitall(n_neighbors, recv_reqs.data(), MPI_STATUSES_IGNORE);
unpack_all_fields_halo(exec_halo, d_recv, state_views);
compute_boundary_stencil(exec_halo, state_views);

// 6. Wait for sends to finish (safe to reuse d_send next step) and sync both streams
MPI_Waitall(n_neighbors, send_reqs.data(), MPI_STATUSES_IGNORE);
exec_halo.fence();
exec_interior.fence();
```

**Asynchronous Progress Caveat**: Some MPI implementations only advance rendezvous transfers inside MPI calls (`MPI_Test`/`MPI_Waitall`). If `nsys` shows messages stalling until `MPI_Waitall` even with overlap, check whether your cluster supports an MPI progress thread (`MPICH_ASYNC_PROGRESS=1` / UCX async progress) or issue a lightweight `MPI_Testall` midpoint during long CPU interior sweeps.

## Verification

- **Timeline (`nsys --trace=cuda,nvtx,osrt,mpi`)**: Verify `compute_interior_stencil` overlaps with `MPI_Isend`..`MPI_Waitall` on the timeline, message count per step drops by `n_fields`, and total step wall time decreases.
- **Numerical (B4B-preserving)**: Interior + boundary split must produce **`0 ULP` (bit-for-bit identical)** output compared to the single-domain stencil (`library/fp-repro-checks.md`). Any diff signals a missing boundary cell or double-updated overlap cell!

## Presenting this to the user

Show:
1. Message count reduction and average message size increase from multi-field aggregation.
2. Timeline overlap efficiency (fraction of `MPI_Waitall` hidden behind `compute_interior_stencil`).
3. Strong-scaling speedup across node counts and `0 ULP` verification against the un-split stencil.
