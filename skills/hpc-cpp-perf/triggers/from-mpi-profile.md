# Pattern Triggers: From MPI & Multi-Node Profiling Output

Use this file when you have **distributed MPI profiling output** from **`nsys --trace=cuda,nvtx,osrt,mpi --mpi-impl=openmpi|mpich`**, **Score-P / Vampir / Scalasca**, **IPM / mpiP**, **CrayPAT**, **Intel Trace Analyzer**, **OSU Micro-Benchmarks**, or a multi-node strong-scaling breakdown.

Read the quick-match table, confirm using the matching paragraph below, and open **only** the matched `patterns/<name>.md` file(s) (plus `library/mpi-gpu-aware.md` for GPU-aware stack checks).

## Quick-Match Table

| MPI Profiler / Strong-Scaling Signal | Scope | Pattern | File |
| :--- | :--- | :--- | :--- |
| Explicit H2D/D2H `cudaMemcpy`/`deep_copy` brackets every `MPI_Isend`/`MPI_Irecv` on the `nsys` timeline, or PCIe bounce buffers dominate halo time | MPI + Kokkos | GPU-Aware MPI & Device Packing | `patterns/mpi-gpu-aware-staging.md` |
| `MPI_Waitall` sits strictly serialized with interior compute kernels; high unexpected-message overhead; or hundreds of tiny messages (<4 KB) per timestep | MPI + Kokkos | Halo Overlap & Message Aggregation | `patterns/mpi-halo-overlap.md` |
| Structured multi-block per-field blocking halo calls / seam-corner stalls, OR unstructured mesh scattered indirect pack/unpack or heterogeneous GPU/CPU rank stalls | MPI + Kokkos | Structured & Unstructured Mesh Halos | `patterns/mpi-mesh-halo-patterns.md` |
| High CPU overhead in repeated identical halo `MPI_Isend`/`MPI_Irecv` or collective matching across thousands of timesteps; multi-threaded pack waiting to send | MPI Distributed | Persistent & Partitioned MPI (MPI-4) | `patterns/mpi-persistent-partitioned.md` |
| `MPI_Allreduce`, `MPI_Barrier`, or `MPI_Alltoallv` dominates scaling; wide per-rank variance in collective entry time (late-arriver load imbalance) | MPI Distributed | Collective & Load-Imbalance Triage | `patterns/mpi-collective-bottlenecks.md` |
| Lock contention inside MPI progress engine (`MPI_THREAD_MULTIPLE`), multiple ranks sharing one GPU, cross-NUMA NIC traffic, or slow `MPI_Type_create_subarray` on GPU buffers | MPI + Kokkos | Thread Safety, Placement & Datatypes | `patterns/mpi-thread-safety-and-placement.md` |
| Rank 0 spends minutes in `MPI_Gather`/`MPI_Bcast` + file write/read, or Darshan/`nsys` shows uncoordinated independent POSIX/HDF5 writes stalling on Lustre/GPFS | MPI Distributed | Parallel MPI-IO & Rank-0 Serialization | `patterns/mpi-io-and-rank0-serialization.md` |
| Dominant time is inside `libmpi`, `libucp`, `libucc`, or `libfabric` collectives/transfers despite good overlap and buffer sizing | MPI Distributed | MPI / Fabric Stack Version Check | `patterns/library-version-upgrade.md` |

---

## Pattern Confirmations

### GPU-Aware MPI & Device Packing (`patterns/mpi-gpu-aware-staging.md`)
`nsys` timeline shows `Kokkos::deep_copy` (D2H) immediately before `MPI_Isend` and H2D immediately after `MPI_Waitall`, adding two extra PCIe crossings plus host staging overhead to every halo exchange. Passing device `View` pointers directly to GPU-aware MPI (GPUDirect RDMA / ROCm RDMA / NVLink IPC)—with contiguous device-side pack/unpack kernels and a compile-time host-staging fallback—cuts both latency and host memory traffic dramatically.

### Halo Overlap & Message Aggregation (`patterns/mpi-halo-overlap.md`)
`nsys --trace=mpi` or Score-P shows GPU/CPU compute completely idle during `MPI_Waitall`, OR shows dozens of tiny per-variable / per-level `MPI_Isend` calls to the same neighbor per timestep, OR shows late-posted receives causing unexpected-message buffering. Pre-posting `MPI_Irecv`, fusing multi-field neighbor halos into one contiguous packed buffer per peer, and splitting interior vs. boundary compute onto independent Kokkos execution space instances (`partition_space`) hides communication behind interior computation.

### Persistent & Partitioned MPI (`patterns/mpi-persistent-partitioned.md`)
Time-stepping stencil or spectral codes execute the exact same neighbor exchange or collective signature tens of thousands of times, and profiling shows non-trivial MPI setup/matching overhead or idle threads waiting for an entire halo buffer to finish packing before `MPI_Isend` starts. MPI persistent requests (`MPI_Send_init`/`MPI_Recv_init`, MPI-4 `MPI_Allreduce_init`) amortize route/matching setup, while MPI-4.0 partitioned communication (`MPI_Psend_init`/`MPI_Precv_init`, `MPI_Pready`, `MPI_Parrived`) lets OpenMP threads or sub-blocks release chunks onto the network as soon as each partition is packed.

### Collective & Load-Imbalance Triage (`patterns/mpi-collective-bottlenecks.md`)
Strong scaling flattens and `MPI_Allreduce` / `MPI_Barrier` / `MPI_Alltoallv` climbs above 15–20% of wall time. First separate **synchronization wait from load imbalance** (one slow rank holding up every other rank at the collective) versus **true collective cost** (excessive scalar reductions, redundant barriers, or un-overlapped blocking collectives). Fusing scalar reductions, switching to `MPI_Iallreduce`, removing unnecessary `MPI_Barrier`s, and fixing domain/physics load imbalance resolves the scaling wall—with explicit checks for floating-point collective reproducibility (`library/fp-repro-checks.md`).

### Thread Safety, Placement & Datatypes (`patterns/mpi-thread-safety-and-placement.md`)
Profiling shows MPI lock contention inside `MPI_THREAD_MULTIPLE` when multiple OpenMP threads call MPI concurrently, or `osu_bw` shows half expected inter-node bandwidth due to wrong GPU-to-NIC NUMA binding, or GPU-aware MPI crawls because non-contiguous `MPI_Type_create_subarray` datatypes force hidden host pack/unpack loops. Switching to `MPI_THREAD_FUNNELED` (or MPI-4 partitioned comms), enforcing 1-rank-per-GPU/GCD with NIC-local affinity, and packing non-contiguous halos on the GPU before calling MPI restores wire-rate communication.

### MPI / Fabric Stack Version Check (`patterns/library-version-upgrade.md`)
`perf` or `nsys` spends dominant cycles inside `libmpi`/`libucp`/`libucc`/`libfabric` even after message aggregation and GPU-awareness are verified. Check `references/library-versions.md` and `library/mpi-gpu-aware.md` to confirm `MPICH_GPU_SUPPORT_ENABLED=1`, UCX/UCC collective offload, and up-to-date Cray MPICH / Open MPI / MPICH `spack-stack` modules.

### Structured & Unstructured Mesh Halos (`patterns/mpi-mesh-halo-patterns.md`)
Profiles of structured multi-block/curvilinear grids show repeated single-field blocking halo calls or host-staged boundary copies, while unstructured graph-partitioned meshes show uncoalesced indirect gather/scatter pack kernels or unbatched per-field exchanges. Batching fields per neighbor, coalescing along the contiguous inner (`k`) axis in device pack kernels, keeping face-seam vector rotations on-device, and reordering interior vs. boundary elements unlocks multi-GPU strong scaling.

### Parallel MPI-IO & Rank-0 Serialization (`patterns/mpi-io-and-rank0-serialization.md`)
Darshan, IPM, or `nsys` shows wall time spiking at checkpoint/history output steps because all ranks `MPI_Gather` 3D fields to Rank 0 for serial NetCDF/binary writes (or Rank 0 reads and `MPI_Bcast`s), OR thousands of ranks issue independent unaligned `MPI_File_write_at` / POSIX writes that thrash Lustre OSTs. Switching to collective `MPI_File_write_at_all` / parallel NetCDF-4 / PnetCDF / PIO collective I/O (or async I/O quilting) eliminates the I/O wall.
