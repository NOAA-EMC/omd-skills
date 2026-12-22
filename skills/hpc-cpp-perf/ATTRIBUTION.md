# Attribution

**Team:** OMD - Modeling Division

**Author:** Barry Baker (OMD)

`hpc-cpp-perf` — unified C++, Kokkos, and MPI performance diagnosis and
optimization: portable Kokkos (CUDA, HIP, SYCL, OpenMP, Serial), distributed
MPI (GPU-aware MPI, halo overlap, MPI-4 persistent/partitioned comms,
collectives, parallel MPI-IO), and host-only x86 C/C++ patterns, routed from
GPU, MPI, or CPU profiling output or directly from source code.

## Relation to the `nsight` skill

This skill owns diagnosis and code optimization. Profiling collection
(`nsys`, `ncu`) and the gated ChiefPort Fortran-to-Kokkos porting workflow
stay in the sibling `nsight` skill; cross-references such as
`../nsight/references/ieee754-compiler-flags.md` assume that sibling layout.

## Third-party patterns

The three-tier progressive-loading architecture and the adapted x86 CPU
C/C++ patterns derive from Intel Performance Skills
(<https://github.com/intel/intel-performance-skills>), MIT-licensed. See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the adapted files and
the full MIT license text.

## License

OMD-original content in this subtree falls under the root [LICENSE](../../LICENSE)
(public domain, U.S. Government work). Adapted Intel-derived patterns retain
the MIT terms recorded in `THIRD_PARTY_NOTICES.md`.
