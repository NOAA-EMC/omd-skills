# Pattern: Non-Blocking Halo Overlap & Message Aggregation

**Scope**: `[MPI + GPU]` — Applies to stencil, finite-volume, and domain-decomposed PDE solvers on both CPU and GPU clusters.

## When to apply

- **MPI / GPU profiling signals (`nsys --trace=cuda,nvtx,osrt,mpi`, Score-P, IPM)**:
  - `MPI_Waitall` or `MPI_Sendrecv` sits strictly serialized with interior grid computation on the timeline (GPU/CPU idle during network wait).
  - High message count with tiny average message size (`< 4-8 KB`, e.g. sending each prognostic field `u, v, T, q` or each vertical level in a separate `MPI_Isend`).
  - Elevated unexpected-message queue time because senders call `MPI_Isend` before receivers post `MPI_Irecv`.
- **Source code signals**:
  - Blocking `MPI_Send`/`MPI_Recv`/`MPI_Sendrecv` inside timestep loops.
  - `MPI_Isend`/`MPI_Irecv` immediately followed by `MPI_Waitall` with zero overlapped computation in between.
  - Loop over `n_vars` or `n_levels` issuing separate MPI calls to the exact same neighbor rank.

## Why this is slow

1. **Latency bound (message fragmentation)**: Every MPI send pays fixed software + NIC injection latency (~2-10 us). Sending 10 separate 2 KB field halos to the same neighbor pays 10x the latency of one aggregated 20 KB buffer.
2. **Exposed communication**: Updating interior cells does not depend on ghost/halo cells from the current step. Running interior compute *after* `MPI_Waitall` leaves all compute resources idle while packets traverse the fabric.
3. **Unexpected messages**: Posting `MPI_Isend` before the peer posts `MPI_Irecv` forces MPI to allocate bounce buffers and copy data later on the receiver.

## The fix

Apply all three steps together: **(1) aggregate multi-field halos per neighbor**, **(2) pre-post `MPI_Irecv` before packing/sending**, **(3) overlap interior compute** (on a second async queue/`nowait` task when offloaded):

```fortran
! 1. Pre-post ALL non-blocking receives BEFORE packing or sending
do n = 1, n_neighbors
  call MPI_Irecv(recvbuf(:,n), recv_cnt(n), MPI_DOUBLE_PRECISION, &
                 neighbors(n), tag, comm, recv_reqs(n), ierr)
end do

! 2. Pack ALL fields for each neighbor into ONE contiguous buffer per peer
!    (field-major buffer: unit stride along the packed halo index)
call pack_all_fields_halo(sendbuf)   ! device or host, per gpu-aware path

! 3. Launch ALL aggregated non-blocking sends
do n = 1, n_neighbors
  call MPI_Isend(sendbuf(:,n), send_cnt(n), MPI_DOUBLE_PRECISION, &
                 neighbors(n), tag, comm, send_reqs(n), ierr)
end do

! 4. Overlap: compute halo-independent INTERIOR while MPI is in flight
call compute_interior_stencil(...)  ! first index innermost, halo ring excluded

! 5. Complete MPI receives, unpack, compute boundary ring
call MPI_Waitall(n_neighbors, recv_reqs, MPI_STATUSES_IGNORE, ierr)
call unpack_all_fields_halo(recvbuf)
call compute_boundary_stencil(...)

! 6. Sends complete => sendbuf safe to reuse next step
call MPI_Waitall(n_neighbors, send_reqs, MPI_STATUSES_IGNORE, ierr)
```

**Async progress caveat**: Some MPI implementations only advance rendezvous transfers inside MPI calls (`MPI_Test`/`MPI_Waitall`). If `nsys` shows messages stalling until `MPI_Waitall` even with overlap, check whether your cluster supports an MPI progress thread (`MPICH_ASYNC_PROGRESS=1` / UCX async progress) or issue a lightweight `MPI_Testall` midpoint during long interior sweeps.

**Fortran packing note**: pack loops should fill the 1D buffer with the halo index innermost and fields in a fixed documented order (`buf((v-1)*nhalo + h)`); the unpack loop must mirror it exactly. Aggregating fields changes buffer layout, not values - `0 ULP` still applies.

## Verification

- **Timeline (`nsys --trace=cuda,nvtx,osrt,mpi`)**: Verify `compute_interior_stencil` overlaps with `MPI_Isend`..`MPI_Waitall` on the timeline, message count per step drops by `n_fields`, and total step wall time decreases.
- **Numerical (B4B-preserving)**: Interior + boundary split must produce **`0 ULP`** output compared to the single-domain stencil (`library/fp-repro-checks.md`). Any diff signals a missing boundary cell or double-updated overlap cell!

## Presenting this to the user

Show:
1. Message count reduction and average message size increase from multi-field aggregation.
2. Timeline overlap efficiency (fraction of `MPI_Waitall` hidden behind `compute_interior_stencil`).
3. Strong-scaling speedup across node counts and `0 ULP` verification against the un-split stencil.
