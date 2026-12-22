# Pattern: Persistent & Partitioned MPI Communication (MPI-3 / MPI-4)

**Scope**: `[MPI Distributed]` — Applies to iterative stencil/halo exchanges and fixed-topology collectives across hundreds to millions of timesteps.

## When to apply

- **MPI profiling signals (`nsys --trace=mpi`, Score-P, IPM)**:
  - High CPU software overhead inside repeated identical `MPI_Isend`/`MPI_Irecv` or `MPI_Iallreduce` calls across long timestep loops (same peers, same buffer addresses, same counts/tags every step).
  - Multi-threaded CPU/OpenMP halo packing finishes unevenly across threads, leaving early-finishing threads waiting at an OpenMP barrier before a single `MPI_Isend` can inject data into the NIC.
- **Source code signals**:
  - Timestep loop calls `MPI_Isend`/`MPI_Irecv` (or `MPI_Allreduce`) thousands of times with static buffer pointers, counts, datatypes, and neighbor ranks.

## Why this is slow

Standard non-blocking calls (`MPI_Isend`/`MPI_Irecv`/`MPI_Iallreduce`) allocate request state, validate arguments, and perform protocol/route setup on every single timestep. Furthermore, standard point-to-point sends cannot transmit any bytes until the **entire** halo buffer is packed—preventing thread-level pipelining between packing and network injection.

- **MPI Persistent Communication** (`MPI_Send_init`/`MPI_Recv_init`, and MPI-4.0 **Persistent Collectives** like `MPI_Allreduce_init`, `MPI_Neighbor_alltoallv_init`) moves request creation, matching hints, and schedule planning **once** outside the time loop (`MPI_Startall` per step).
- **MPI-4.0 Partitioned Communication** (`MPI_Psend_init`/`MPI_Precv_init`, `MPI_Pready`, `MPI_Parrived`) splits a persistent buffer into `P` partitions so each OpenMP thread or tile marks its partition ready immediately—overlapping packing and network transfer while avoiding heavy per-message tag-queue lock contention (note: concurrent multi-threaded `MPI_Pready` calls still require `MPI_Init_thread(..., MPI_THREAD_MULTIPLE, ...)`).

## The fix

### Level 1: Persistent Point-to-Point & Persistent Collectives (Broadly Supported)

```cpp
// INITIALIZE ONCE (outside timestep loop)
std::vector<MPI_Request> reqs(2 * n_neighbors);
for (int n = 0; n < n_neighbors; ++n) {
  MPI_Recv_init(recv_buf[n], recv_cnt[n], MPI_DOUBLE,
                neighbors[n], tag, comm, &reqs[n]);
  MPI_Send_init(send_buf[n], send_cnt[n], MPI_DOUBLE,
                neighbors[n], tag, comm, &reqs[n_neighbors + n]);
}

// MPI-4.0 Persistent Collective (check #if MPI_VERSION >= 4)
#if MPI_VERSION >= 4
MPI_Request red_req;
MPI_Allreduce_init(local_diag, global_diag, n_diag, MPI_DOUBLE,
                   MPI_SUM, comm, MPI_INFO_NULL, &red_req);
#endif

// TIMESTEP LOOP: zero request allocation or schedule rebuild
for (int step = 0; step < nsteps; ++step) {
  pack_halos(send_buf);
  MPI_Startall(static_cast<int>(reqs.size()), reqs.data());
  compute_interior();
  MPI_Waitall(static_cast<int>(reqs.size()), reqs.data(), MPI_STATUSES_IGNORE);
  unpack_halos(recv_buf);
  compute_boundary();
}

// FINALIZE ONCE
for (auto& r : reqs) MPI_Request_free(&r);
```

### Level 2: MPI-4.0 Partitioned Point-to-Point (Multi-Threaded CPU Packing Overlap)

Guard with `#if MPI_VERSION >= 4` (supported in MPICH 4.x+, Open MPI 5.x+, Cray MPICH with MPI-4 support):

```cpp
#if MPI_VERSION >= 4
// Initialize ONCE: split send buffer into n_parts partitions of part_cnt doubles each
MPI_Request psend_req, precv_req;
MPI_Precv_init(recv_buf, n_parts, part_cnt, MPI_DOUBLE, peer, tag, comm, MPI_INFO_NULL, &precv_req);
MPI_Psend_init(send_buf, n_parts, part_cnt, MPI_DOUBLE, peer, tag, comm, MPI_INFO_NULL, &psend_req);

// Inside timestep loop:
MPI_Start(&precv_req);
MPI_Start(&psend_req);

#pragma omp parallel for schedule(static)
for (int p = 0; p < n_parts; ++p) {
  pack_partition(p, send_buf + p * part_cnt);
  // Requires MPI_Init_thread(..., MPI_THREAD_MULTIPLE, ...): MPI can transmit partition p immediately!
  MPI_Pready(p, psend_req);
}

compute_interior();
MPI_Wait(&precv_req, MPI_STATUS_IGNORE);
MPI_Wait(&psend_req, MPI_STATUS_IGNORE);
#endif
```

*(Note: Concurrent `MPI_Pready` calls from worker threads require `MPI_THREAD_MULTIPLE`—never run Level 2 under `MPI_THREAD_FUNNELED`. Once `MPI_Pready(p, psend_req)` is called, do not modify partition `p` until `MPI_Wait` completes, and always use fixed-address persistent buffers—never reallocate `std::vector` inside the loop!)*

## Verification

- **MPI standard support check**: Verify `MPI_Get_version(&ver, &subver)` returns `>= 4.0` before enabling persistent collectives or partitioned point-to-point; retain Level 1 or standard `MPI_Iallreduce` as `#else` fallback.
- **Numerical**: Strictly **B4B-preserving (`0 ULP`)** for point-to-point persistent/partitioned halo exchanges (`library/fp-repro-checks.md`).
- **Profiling**: Measure halo exchange time across >=1,000 steps in `nsys --trace=mpi` / IPM / Comb-style microbenchmarks to verify lower CPU overhead and faster strong scaling.

## Presenting this to the user

Report:
1. Whether Level 1 (persistent P2P/collectives) or Level 2 (MPI-4 partitioned P2P) was applied, plus `#if MPI_VERSION >= 4` fallback guard.
2. Persistent buffer lifetime guarantee (allocated once outside the timestep loop).
3. Before/after halo exchange latency/scaling and `0 ULP` verification.
