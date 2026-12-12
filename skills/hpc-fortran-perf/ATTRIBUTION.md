# Attribution

**Team:** OMD - Modeling Division

**Author:** Barry Baker (OMD)

`hpc-fortran-perf` - unified Fortran performance diagnosis and optimization:
host Fortran CPU kernels (column-major layout, array temporaries, intrinsics,
OpenMP), GPU offload (OpenACC, OpenMP target, legacy CUDA Fortran), and
distributed MPI (halo overlap, MPI-4 persistent/partitioned comms, collective
triage, parallel MPI-IO via the Fortran NetCDF/HDF5 APIs), routed from GPU,
MPI, or CPU profiling output or directly from source code. The skill follows
the optimization workflow of `hpc-cpp-perf`.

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
