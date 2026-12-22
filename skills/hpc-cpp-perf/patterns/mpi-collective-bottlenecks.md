# Pattern: Collective Scaling & Load-Imbalance Triage

**Scope**: `[MPI Distributed]` — Applies to global reductions (`MPI_Allreduce`), barriers (`MPI_Barrier`), transposes (`MPI_Alltoall`/`MPI_Alltoallv`), and broadcasts (`MPI_Bcast`).

> **IEEE 754 Reproducibility Note**: Changing `MPI_Allreduce` rank count, message bundling, or GPU collective backends (e.g., UCC) can alter the floating-point reduction tree order by rounding ε. Check `library/fp-repro-checks.md` if strict cross-rank-count B4B identity is required.

## When to apply

- **MPI profiling signals (`nsys --trace=mpi`, Score-P, IPM, CrayPAT)**:
  - `MPI_Allreduce`, `MPI_Barrier`, or `MPI_Alltoallv` accounts for `> 15–20%` of total wall-clock time and grows rapidly with node count.
  - Per-rank timing profiles show wide skew (e.g., rank 0 spends 45% in `MPI_Allreduce`, while rank 17 spends 2% in `MPI_Allreduce` and 95% in physics/chemistry).
- **Source code signals**:
  - Multiple consecutive scalar `MPI_Allreduce` calls in the same timestep (e.g., separate reductions for max CFL, total mass, total energy, convergence residual).
  - Leftover `MPI_Barrier(comm)` calls inside production timestep loops (often inserted for timing or debugging).
  - Blocking `MPI_Allreduce` where independent local work exists that could run concurrently.

## Why this is slow

1. **Disguised Load Imbalance (Most Common Trap!)**: Fast ranks arrive early at `MPI_Allreduce` and sit idle waiting for the single slowest rank (e.g., a sunlit radiation column, deep convection subdomain, or wet-grid ocean tile). Profiling blames `MPI_Allreduce`, even though the real root cause is **computational load imbalance**, not the network!
2. **Latency Multiplication**: Five separate 1-double `MPI_Allreduce` calls execute 5 full `O(log P)` network tree traversals instead of 1.
3. **Unnecessary Global Barriers**: `MPI_Barrier` adds synchronization jitter (`OS noise` amplification across thousands of ranks) without transferring any data.

## The fix

### Step 1: Diagnose Load Imbalance vs. True Collective Cost FIRST

Measure per-rank local compute time before the collective (or inspect Score-P/IPM min/avg/max collective time across ranks):
- **If `max(collective_time) >> min(collective_time)`**: The bottleneck is **load imbalance**, not MPI! Fix domain decomposition (e.g., space-filling curves, masked land-tile elimination in ocean models, cyclic/blocked column distribution for solar radiation/physics) before touching MPI calls.
- **If all ranks enter together and `min(collective_time)` is still high**: Apply Steps 2–4 below.

### Step 2: Fuse Multiple Scalar Reductions into One Vector `MPI_Allreduce`

```cpp
// BEFORE: 3 separate global tree synchronizations per timestep
MPI_Allreduce(&local_mass, &global_mass, 1, MPI_DOUBLE, MPI_SUM, comm);
MPI_Allreduce(&local_energy, &global_energy, 1, MPI_DOUBLE, MPI_SUM, comm);
MPI_Allreduce(&local_moisture, &global_moisture, 1, MPI_DOUBLE, MPI_SUM, comm);

// AFTER: 1 global tree synchronization for all 3 sums (3x lower latency)
double local_sums[3]  = {local_mass, local_energy, local_moisture};
double global_sums[3] = {0.0, 0.0, 0.0};
MPI_Allreduce(local_sums, global_sums, 3, MPI_DOUBLE, MPI_SUM, comm);
```

*(Note: You can even pack `MPI_MAX` quantities into a `MPI_MAX` vector reduction separately from `MPI_SUM`, reducing total calls from `N` to at most 2.)*

### Step 3: Overlap Collectives with Independent Local Compute (`MPI_Iallreduce`)

```cpp
MPI_Request req;
MPI_Iallreduce(local_sums, global_sums, 3, MPI_DOUBLE, MPI_SUM, comm, &req);

// Perform local work that does NOT depend on global_sums
update_local_diagnostics();

MPI_Wait(&req, MPI_STATUS_IGNORE);
```

### Step 4: Delete Production `MPI_Barrier`s & Check Sub-Communicators / UCC

- Remove any `MPI_Barrier` inside timestep loops (use `MPI_Barrier` only outside timed production regions or guarded by `#ifdef DEBUG_TIMING`).
- If a reduction only involves a subset of ranks (e.g., one cubed-sphere face, an ensemble member, or a vertical column slab), use a split sub-communicator (`MPI_Comm_split`) instead of `MPI_COMM_WORLD`.
- On GPU clusters running large device collectives, enable hardware/UCC GPU collectives (`library/mpi-gpu-aware.md`).

### Step 5: Replace Sparse `MPI_Alltoallv` with Graph / Cartesian Neighborhood Collectives

When each rank only communicates with a small set of neighbors (e.g., 4–8 structured multi-block peers or 6–12 graph-partitioned mesh neighbors) but the code uses `MPI_Alltoallv` with mostly zero counts, the `O(P)` count/displacement arrays and global metadata kill strong scaling. Build a distributed graph topology once and use `MPI_Neighbor_alltoallv` (or MPI-4 `MPI_Neighbor_alltoallv_init`):

```cpp
// Build sparse neighbor topology ONCE during mesh/domain setup
MPI_Comm graph_comm;
MPI_Dist_graph_create_adjacent(
    comm,
    n_in_neighbors,  in_ranks.data(),  MPI_UNWEIGHTED,
    n_out_neighbors, out_ranks.data(), MPI_UNWEIGHTED,
    MPI_INFO_NULL, /*reorder=*/0, &graph_comm);

// Sparse exchange scales O(deg) instead of O(P)!
MPI_Neighbor_alltoallv(
    send_buf, send_counts.data(), send_displs.data(), MPI_DOUBLE,
    recv_buf, recv_counts.data(), recv_displs.data(), MPI_DOUBLE,
    graph_comm);
```

## Verification

- **Load-balance check**: Report `min / median / max` rank compute time and collective wait time before and after.
- **Scaling check**: Measure strong scaling across 2× and 4× node counts; confirm collective fraction drops and scaling slope improves.
- **Numerical (`library/fp-repro-checks.md`)**: Verify zero `NaN`/`Inf` and check Abs/Rel/ULP tolerances against baseline (fusing independent `MPI_SUM` scalars into a 3-element `MPI_Allreduce` normally preserves `0 ULP` per scalar at fixed rank count; switching collective algorithms or rank counts may introduce rounding-level ε).

## Presenting this to the user

Always report:
1. **Load-imbalance vs. network verdict** (min/max per-rank collective time ratio).
2. Exact collective optimizations applied (scalar fusion, `MPI_Iallreduce` overlap, `MPI_Barrier` removal, sub-communicators, or load rebalancing).
3. Before/after collective runtime share, multi-node scaling gain, and IEEE 754 ULP check.
