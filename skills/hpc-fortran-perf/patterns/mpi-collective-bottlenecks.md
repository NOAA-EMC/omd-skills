# Pattern: Collective Scaling & Load-Imbalance Triage

**Scope**: `[MPI Distributed]` — Global reductions (`MPI_Allreduce`), barriers (`MPI_Barrier`), transposes (`MPI_Alltoall`/`MPI_Alltoallv`), broadcasts (`MPI_Bcast`).

> **IEEE 754 Reproducibility Note**: Changing `MPI_Allreduce` rank count, message bundling, or GPU collective backends (e.g., UCC) can alter the floating-point reduction tree order by rounding epsilon. Check `library/fp-repro-checks.md` if strict cross-rank-count B4B identity is required.

## When to apply

- **MPI profiling signals (`nsys --trace=mpi`, Score-P, IPM, CrayPAT)**:
  - `MPI_Allreduce`, `MPI_Barrier`, or `MPI_Alltoallv` accounts for `> 15-20%` of total wall-clock time and grows rapidly with node count.
  - Per-rank timing profiles show wide skew (e.g., rank 0 spends 45% in `MPI_Allreduce`, while rank 17 spends 2% in `MPI_Allreduce` and 95% in physics/chemistry).
- **Source code signals**:
  - Multiple consecutive scalar `MPI_Allreduce` calls in the same timestep (max CFL, total mass, total energy, convergence residual - each its own call).
  - Leftover `MPI_Barrier(comm)` calls inside production timestep loops (inserted for timing/debugging).
  - Blocking `MPI_Allreduce` where independent local work exists that could run concurrently.

## Why this is slow

1. **Disguised Load Imbalance (Most Common Trap!)**: Fast ranks arrive early at `MPI_Allreduce` and sit idle waiting for the single slowest rank (sunlit radiation column, deep convection subdomain, wet-grid ocean tile). Profiling blames `MPI_Allreduce`, even though the real root cause is **computational load imbalance**, not the network!
2. **Latency Multiplication**: Five separate 1-double `MPI_Allreduce` calls execute 5 full `O(log P)` network tree traversals instead of 1.
3. **Unnecessary Global Barriers**: `MPI_Barrier` adds synchronization jitter (OS-noise amplification across thousands of ranks) without transferring any data.

## The fix

### Step 1: Diagnose Load Imbalance vs. True Collective Cost FIRST

Measure per-rank local compute time before the collective (or inspect Score-P/IPM min/avg/max collective time across ranks; Fortran-friendly: time with `MPI_Wtime()` around compute segments, then `MPI_Reduce` min/max/median estimates *outside* timed regions once):
- **If `max(collective_time) >> min(collective_time)`**: The bottleneck is **load imbalance**, not MPI! Fix domain decomposition (space-filling curves, masked land/wet-tile elimination, cyclic/blocked column distribution for solar radiation/physics) before touching MPI calls.
- **If all ranks enter together and `min(collective_time)` is still high**: Apply Steps 2-4 below.

### Step 2: Fuse Multiple Scalar Reductions into One Vector `MPI_Allreduce`

```fortran
! BEFORE: 3 separate global tree synchronizations per timestep
call MPI_Allreduce(local_mass,     global_mass,     1, MPI_DOUBLE_PRECISION, MPI_SUM, comm, ierr)
call MPI_Allreduce(local_energy,   global_energy,   1, MPI_DOUBLE_PRECISION, MPI_SUM, comm, ierr)
call MPI_Allreduce(local_moisture, global_moisture, 1, MPI_DOUBLE_PRECISION, MPI_SUM, comm, ierr)

! AFTER: 1 global tree synchronization for all 3 sums (3x lower latency)
local_sums  = [local_mass, local_energy, local_moisture]
call MPI_Allreduce(local_sums, global_sums, 3, MPI_DOUBLE_PRECISION, MPI_SUM, comm, ierr)
```

*(Pack `MPI_MAX` quantities into a separate `MPI_MAX` vector reduction: total calls drop from N to at most 2.)*

### Step 3: Overlap Collectives with Independent Local Compute (`MPI_Iallreduce`)

```fortran
type(MPI_Request) :: req
call MPI_Iallreduce(local_sums, global_sums, 3, MPI_DOUBLE_PRECISION, MPI_SUM, comm, req, ierr)
call update_local_diagnostics()   ! work that does NOT depend on global_sums
call MPI_Wait(req, MPI_STATUS_IGNORE, ierr)
```

### Step 4: Delete Production `MPI_Barrier`s & Check Sub-Communicators / UCC

- Remove `MPI_Barrier` from timestep loops (timing barriers only under a debug switch, never in production runs).
- If a reduction involves only a subset of ranks (one cubed-sphere face, one ensemble member, one column slab), use `MPI_Comm_split` to build that sub-communicator instead of paying world-wide synchronization.
- On GPU clusters running large device collectives, enable hardware/UCC GPU collectives (`library/mpi-gpu-aware.md`).

### Step 5: Replace Sparse `MPI_Alltoallv` with Graph/Cartesian Neighborhood Collectives

When each rank talks to only a few neighbors (4-8 structured peers, 6-12 graph-partitioned mesh neighbors) but the code uses `MPI_Alltoallv` with mostly-zero counts, the `O(P)` metadata kills strong scaling. Build the topology once with `MPI_Dist_graph_create_adjacent` (typed handles under `mpi_f08`) and use `MPI_Neighbor_alltoallv` (or MPI-4 `MPI_Neighbor_alltoallv_init`) - cost scales `O(degree)`, not `O(P)`.

## Verification

- **Load-balance check**: Report `min / median / max` rank compute time and collective wait time before and after.
- **Scaling check**: Measure strong scaling across 2x and 4x node counts; confirm collective fraction drops and scaling slope improves.
- **Numerical (`library/fp-repro-checks.md`)**: Verify zero `NaN`/`Inf` and Abs/Rel tolerances against baseline (fusing independent `MPI_SUM` scalars into a 3-element `MPI_Allreduce` normally preserves each scalar at fixed rank count; switching algorithms or rank counts may introduce rounding-level epsilon).

## Presenting this to the user

Always report:
1. **Load-imbalance vs. network verdict** (min/max per-rank collective time ratio).
2. Exact collective optimizations applied (scalar fusion, `MPI_Iallreduce` overlap, `MPI_Barrier` removal, sub-communicators, or load rebalancing).
3. Before/after collective runtime share, multi-node scaling gain, and IEEE 754 ULP check.
