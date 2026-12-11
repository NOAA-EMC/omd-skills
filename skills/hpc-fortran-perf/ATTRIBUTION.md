# Attribution

**Team:** OMD - Modeling Division

**Author:** Barry Baker (OMD)

`hpc-fortran-perf` - unified Fortran performance diagnosis and optimization:
host Fortran CPU kernels (column-major layout, array temporaries, intrinsics,
OpenMP), GPU offload (OpenACC, OpenMP target, legacy CUDA Fortran), and
distributed MPI (halo overlap, MPI-4 persistent/partitioned comms, collective
triage, parallel MPI-IO via the Fortran NetCDF/HDF5 APIs), routed from GPU,
MPI, or CPU profiling output or directly from source code. It is the Fortran
sibling of `hpc-cpp-perf`; for C++/Kokkos code use that skill instead.

## Relation to the `nsight` and `hpc-cpp-perf` skills

This skill owns Fortran diagnosis and code optimization. Profiling collection
(`nsys`, `ncu`) stays in the sibling `nsight` skill; the gated ChiefPort
Fortran-to-Kokkos porting workflow also lives there. Once a ChiefPort session
has translated a routine to C++/Kokkos, further optimization of that code
belongs to `hpc-cpp-perf`. Cross-references such as
`../nsight/references/ieee754-compiler-flags.md` assume that sibling layout.

## Third-party patterns

The three-tier progressive-loading architecture and five-section pattern
anatomy mirror the sibling `hpc-cpp-perf` skill, which derives them from
Intel Performance Skills (<https://github.com/intel/intel-performance-skills>),
MIT-licensed. The Fortran patterns themselves (column-major layout, array
temporaries, copy-in/copy-out, OpenACC/OpenMP-target data movement, `mpi_f08`
halo idioms) are OMD-original rewrites for Fortran, not copies of upstream
C++ pattern text. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

OMD-original content in this subtree falls under the root [LICENSE](../../LICENSE)
(public domain, U.S. Government work). The inherited architectural conventions
retain the MIT terms recorded in `THIRD_PARTY_NOTICES.md`.
