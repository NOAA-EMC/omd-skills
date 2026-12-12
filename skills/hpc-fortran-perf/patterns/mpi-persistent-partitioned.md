# Pattern: Persistent & Partitioned MPI (MPI-4)

**Scope**: `[MPI Distributed]` — Fixed-topology timestep loops and multi-threaded halo packing, host and GPU-aware paths.

## When to apply

- **MPI profiling signals (`nsys --trace=mpi`, Score-P, IPM)**:
  - High CPU overhead in repeated identical halo `MPI_Isend`/`MPI_Irecv` or collective matching across thousands of timesteps.
  - Multi-threaded CPU/OpenMP halo packing finishes unevenly, leaving early threads waiting before a single `MPI_Isend` can inject data.
- **Source code signals**:
  - Timestep loop calls `MPI_Isend`/`MPI_Irecv` (or `MPI_Allreduce`) thousands of times with static buffer pointers, counts, datatypes, and neighbor ranks.

## Why this is slow

Standard non-blocking calls (`MPI_Isend`/`MPI_Irecv`/`MPI_Iallreduce`) allocate request state, validate arguments, and perform protocol/route setup on every timestep. Furthermore, standard point-to-point sends cannot transmit any bytes until the **entire** halo buffer is packed - preventing thread-level pipelining between packing and network injection.

- **MPI Persistent Communication** (`MPI_Send_init`/`MPI_Recv_init`, and MPI-4.0 **Persistent Collectives** like `MPI_Allreduce_init`, `MPI_Neighbor_alltoallv_init`) moves request creation, matching hints, and schedule planning **once** outside the time loop (`MPI_Startall` per step).
- **MPI-4.0 Partitioned Communication** (`MPI_Psend_init`/`MPI_Precv_init`, `MPI_Pready`, `MPI_Parrived`) splits a persistent buffer into `P` partitions so each OpenMP thread or tile marks its partition ready immediately - overlapping packing and network transfer while avoiding heavy per-message tag-queue lock contention (concurrent multi-threaded `MPI_Pready` calls still require `MPI_Init_thread(..., MPI_THREAD_MULTIPLE, ...)`).

## The fix

### Level 1: Persistent Point-to-Point & Persistent Collectives (`mpi_f08` syntax)

```fortran
! INITIALIZE ONCE (outside timestep loop); buffers allocated once, never realloc'd
type(MPI_Request) :: reqs(2*n_neighbors)
do n = 1, n_neighbors
  call MPI_Recv_init(recvbuf(:,n), recv_cnt(n), MPI_DOUBLE_PRECISION, &
                     neighbors(n), tag, comm, reqs(n), ierr)
  call MPI_Send_init(sendbuf(:,n), send_cnt(n), MPI_DOUBLE_PRECISION, &
                     neighbors(n), tag, comm, reqs(n_neighbors+n), ierr)
end do

! MPI-4.0 persistent collective, only if the stack reports MPI >= 4.0
call MPI_Get_version(mpi_ver, mpi_subver, ierr)
if (mpi_ver >= 4) then
  call MPI_Allreduce_init(local_diag, global_diag, n_diag, MPI_DOUBLE_PRECISION, &
                          MPI_SUM, comm, MPI_INFO_NULL, red_req, ierr)
end if

! TIMESTEP LOOP: zero request allocation or schedule rebuild
do step = 1, nsteps
  call pack_halos(sendbuf)
  call MPI_Startall(2*n_neighbors, reqs, ierr)
  call compute_interior()
  call MPI_Waitall(2*n_neighbors, reqs, MPI_STATUSES_IGNORE, ierr)
  call unpack_halos(recvbuf)
  call compute_boundary()
end do

! FINALIZE ONCE (after last Waitall; buffers may then be freed)
do n = 1, 2*n_neighbors
  call MPI_Request_free(reqs(n), ierr)
end do
```

### Level 2: MPI-4.0 Partitioned Point-to-Point (Multi-Threaded Packing Overlap)

Guard with a runtime `MPI_Get_version` check (`>= 4.0`: MPICH 4.x+, Open MPI 5.x+, Cray MPICH with MPI-4 support); keep Level 1 as the fallback path:

```fortran
! Initialize ONCE: split send buffer into n_parts partitions of part_cnt doubles each
! (declare sendbuf/recvbuf with the ASYNCHRONOUS attribute to match the mpi_f08 dummies)
call MPI_Precv_init(recvbuf, n_parts, int(part_cnt, MPI_COUNT_KIND), MPI_DOUBLE_PRECISION, &
                    peer, tag, comm, MPI_INFO_NULL, precv_req, ierr)
call MPI_Psend_init(sendbuf, n_parts, int(part_cnt, MPI_COUNT_KIND), MPI_DOUBLE_PRECISION, &
                    peer, tag, comm, MPI_INFO_NULL, psend_req, ierr)

! Inside timestep loop:
call MPI_Start(precv_req, ierr)
call MPI_Start(psend_req, ierr)

!$omp parallel do schedule(static) private(ierr)
do p = 1, n_parts
  call pack_partition(p, sendbuf((p-1)*part_cnt+1 : p*part_cnt))
  call MPI_Pready(p-1, psend_req, ierr) ! MPI partition indices start at zero
end do
!$omp end parallel do

call compute_interior()
call MPI_Wait(precv_req, MPI_STATUS_IGNORE, ierr)
call MPI_Wait(psend_req, MPI_STATUS_IGNORE, ierr)
```

*(Once `MPI_Pready(p-1, ...)` is called, do not modify the slice packed by iteration `p` until `MPI_Wait` completes, and always use fixed-address persistent buffers - never reallocate inside the loop! Note the `mpi_f08` typed `MPI_Status` dummy (`MPI_STATUS_IGNORE` is provided for this purpose).)*

> **Binding verification (do not skip)**: partitioned-communication signatures differ across stacks in ways a runtime version check cannot fix. Verified against Open MPI 5.0.11 `mpi_f08`: the per-partition `count` argument is `MPI_COUNT_KIND`, and the `info` argument is **absent** from the `mpi_f08` binding (the MPI-4 standard and Open MPI 6 include `MPI_INFO_NULL` there). Grep your installed `mpi_f08` man pages / test-compile a 5-line probe before adopting Level 2 - and remember `MPI_Get_version` reports the *standard level* the library claims (Open MPI 5.0 reports 3.1 while shipping several MPI-4 bindings), so a `>= 4.0` runtime guard is necessary but not sufficient evidence that a binding exists.

## Verification

- **MPI standard support check**: Verify `MPI_Get_version` returns `>= 4.0` before enabling persistent collectives or partitioned point-to-point; retain Level 1 or standard `MPI_Iallreduce` as fallback.
- **Numerical**: Strictly **B4B-preserving (`0 ULP`)** for point-to-point persistent/partitioned halo exchanges (`library/fp-repro-checks.md`).
- **Profiling**: Measure halo exchange time across >=1,000 steps in `nsys --trace=mpi` / IPM to verify lower CPU overhead and faster strong scaling.

## Presenting this to the user

Report:
1. Whether Level 1 (persistent P2P/collectives) or Level 2 (MPI-4 partitioned P2P) was applied, plus the `MPI_Get_version` fallback guard.
2. Persistent buffer lifetime guarantee (allocated once outside the timestep loop).
3. Before/after halo exchange latency/scaling and `0 ULP` verification.
