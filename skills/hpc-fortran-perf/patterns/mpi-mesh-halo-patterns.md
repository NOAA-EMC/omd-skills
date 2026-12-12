# Pattern: Structured Multi-Block & Unstructured Mesh Halo Optimization

**Scope**: `[MPI + GPU]` — Domain-decomposed PDE solvers using **structured multi-block / cubed-sphere / curvilinear grids** (FV3, MOM6 tripolar) or **unstructured / graph-partitioned meshes**, on CPU and GPU clusters.

## When to apply

- **Structured Multi-Block / Curvilinear Grid signals**:
  - `nsys --trace=mpi` or Score-P shows back-to-back single-field blocking halo updates (each prognostic variable exchanged separately instead of batched).
  - GPU-resident fields are copied to host (`!$acc update self`) just to run legacy CPU halo routines, then copied back.
  - High halo latency at multi-block face seams, coordinate-rotation boundaries, or multi-way tile corners.
- **Unstructured / Graph-Partitioned Mesh signals**:
  - Slow, strided indirect pack/unpack loops over `send_idx`/`recv_idx` lists (Fortran loops gathering `field(k, send_idx(m))` with the wrong index innermost).
  - Separate halo exchange calls per field/tracer instead of grouped neighbor buffers.
  - Serialized halo waits when halo-independent interior elements could overlap, or load skew between heterogeneous rank roles (GPU dynamics ranks vs. CPU physics/radiation ranks).

## Why this is slow

- **Structured Multi-Block Grids**: Subdomains share cardinal edges, multi-way corners, and **block-boundary coordinate transformations** (vector components `(u, v)` swapping or flipping sign across face seams - cubed-sphere edges, tripolar fold). Updating one field at a time multiplies MPI latency by `n_fields`; host-staging adds two PCIe crossings per exchange.
- **Unstructured Meshes**: Graph-partitioned (METIS/ParMETIS) boundary elements are **non-contiguous** horizontally, requiring indirect index lists. Fortran pack loops that loop elements innermost and levels inside stride through memory on both CPU and GPU.
- **Static Topologies**: In both families neighbor connectivity is fixed for the whole run - recreating requests/buffers every substep wastes setup overhead (see `patterns/mpi-persistent-partitioned.md`).

## The fix

### Part A: Structured Multi-Block / Curvilinear Grids

1. **Batch multi-field updates**: one exchange per neighbor per synchronization point (all variables first, or split-phase `start`/`complete` APIs to overlap interior work - `patterns/mpi-halo-overlap.md`).
2. **Pack coalesced slabs, rotate seams in the unpack loop**: pack all fields per face/edge (and corner) into one contiguous buffer with the packed index innermost; apply seam vector rotations (sign flips, component swaps) inside the unpack loop where the data already is - on device when offloaded, via `host_data use_device_ptr` MPI when GPU-aware (`patterns/mpi-gpu-aware-staging.md`).
3. Note for ESMF-based codes: prefer one `ESMF_FieldHaloStore`/`Halo` per field *group* at the same sync point over hand-rolled per-field blocking exchanges - but profile it the same way; ESMF does not repeal message-latency arithmetic.

### Part B: Unstructured / Graph-Partitioned Meshes

1. **Coalesce indirect gather/scatter along the contiguous first index**: for fields stored `(nlev, nelem)` (unit stride in `k`), loop elements in the *outer* pack loop and `k` innermost so each column copy is contiguous:

```fortran
! Coalesced indirect halo pack for (nlev, nelem) unstructured storage
do m = 1, n_send                      ! boundary element (indirect)
  elem = send_idx(m)
  do k = 1, nlev                      ! innermost: unit stride in field(k,elem)
    buf(k, m) = field_a(k, elem)
    buf(k + nlev, m) = field_b(k, elem)   ! fields stacked in fixed order
  end do
end do
```

2. **Group fields & bind persistent requests**: one contiguous buffer per neighbor holding all substep fields; bind to persistent requests once (`patterns/mpi-persistent-partitioned.md`).
3. **Reorder interior vs. boundary elements at init**: partition owned elements into halo-independent interior `[1, n_interior)` and halo-dependent boundary `[n_interior, n_owned)`; compute interior while MPI flies (`patterns/mpi-halo-overlap.md`).
4. **Heterogeneous rank roles**: isolate intracommunicators per role, enforce 1-rank-per-GPU for GPU roles (`patterns/mpi-thread-safety-and-placement.md`), and profile inter-role transfer stalls separately from intra-role halos.

## Verification

- **Numerical (CRITICAL - B4B-Preserving)**: Halo exchanges and seam rotations are pure data movement + sign/swap permutations. Assert **`0 ULP`** across single-field vs. batched, host-staged vs. GPU-aware, and across seams/corners/partition boundaries (`library/fp-repro-checks.md`).
- **Profiling (`nsys --trace=cuda,nvtx,osrt,mpi` & `ncu`)**: Confirm pack loops hit unit-stride bandwidth, message count drops by `n_fields`, and interior compute overlaps `MPI_Waitall`.

## Presenting this to the user

Report:
1. Grid topology class addressed (structured multi-block/curvilinear vs. unstructured graph-partitioned).
2. Before/after halo message count, pack-loop bandwidth, and `nsys` overlap fraction.
3. Confirmation of `0 ULP` bit-for-bit identity across block seams/corners or partition boundaries.
