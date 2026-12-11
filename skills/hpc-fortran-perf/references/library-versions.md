# Reference: HPC & `spack-stack` Library Optimization Minimums (Fortran)

Used by `patterns/library-version-upgrade.md` when a profile (`perf report` or `nsys`) shows a dominant hotspot inside a shared library DSO (`.so`) rather than application Fortran source code. Symbol spellings below use the Fortran (trailing-underscore) forms seen in `perf`/`nsys` for Fortran binaries.

## Version & Symbol Lookup Table

| Hot Symbol Pattern (in `perf` / `nsys`) | Library / DSO | Suggested Minimum / Guidance | Reason |
| :--- | :--- | :--- | :--- |
| `dgemm_`, `sgemm_`, `dgemv_`, `saxpy_` | Intel oneMKL (`libmkl_rt.so`, `libmkl_core.so`) | oneMKL `2024.1+` | Updated Sapphire Rapids / Emerald Rapids AVX-512 & AMX GEMM/GEMV kernels and OpenMP threading fixes |
| `dgemv_kernel_*`, `dgemm_kernel_*` | OpenBLAS (`libopenblas.so`) | OpenBLAS `0.3.26+` (or link oneMKL on Intel x86) | Newer Zen4/Sapphire Rapids AVX-512 microkernels; verify dynamic arch dispatch is enabled |
| `fftw_execute*`, `dfftw_*` (Fortran interface) | FFTW3 (`libfftw3.so`) | FFTW `3.3.10+` built with `--enable-avx2 --enable-avx512` (or MKL FFTW interface) | Missing `--enable-avx2`/`--enable-avx512` at `spack-stack` build time silently falls back to SSE2 |
| `H5Dread`, `H5Dwrite`, `H5Z_filter_deflate` | HDF5 (`libhdf5.so`) | HDF5 `1.14.3+` + `zlib-ng` / `libdeflate` | Chunk cache tuning, collective metadata I/O, and SIMD deflate acceleration |
| `nf90_put_var_`, `nf90_get_var_`, `nc_put_vara_*` | NetCDF-Fortran + NetCDF-C (`libnetcdff.so`, `libnetcdf.so`) | NetCDF-C `4.9.2+`, NetCDF-Fortran `4.6+` | Improved HDF5 chunking defaults and parallel NetCDF-4 / PnetCDF paths; Fortran interface must match the C library it was built against |
| `inflate*`, `deflate*`, `adler32*`, `crc32*` | zlib (`libz.so`) | `zlib-ng` `2.1+` (compat mode) or `zlib` `1.3.1+` | AVX2/AVX-512 vectorized inflate/deflate/CRC (2-4x faster NetCDF-4/GRIB2/HDF5 compression) |
| `ZSTD_decompress*`, `ZSTD_compress*` | zstd (`libzstd.so`) | zstd `1.5.5+` | BMI2/AVX2 Huffman & FSE decoding improvements |
| `ESMF_*`, `ESMCI::*` | ESMF Fortran/C++ (`libesmf.so`) | ESMF `8.9+` built with the document's Fortran compiler | Mismatched compiler/flags between ESMF and the application silently defeat inlining and can ABI-break; halo/Regrid paths need the same `mpi_f08` binding |
| OpenACC/OpenMP-target kernel launch overhead in `nsys` with tiny kernels | nvfortran / ifx offload runtime (`libaccnv.so`, `libiomp5.so`) | Current vendor compiler matched to GPU driver; verify with `nvc++ --version`/`nvfortran --version` and driver compatibility | Stale runtimes add per-launch overhead and mishandle `present`/async queues |
| `MPIDI_*`, `MPIR_Allreduce*`, `PMPI_*` | Cray MPICH / MPICH (`libmpi.so`) | MPICH `4.2+` / Cray MPICH `8.1.28+` | CH4/UCX/OFI GPU-aware RDMA, MPI-4 persistent collectives & partitioned point-to-point support |
| `ompi_coll_*`, `mca_pml_ucx_*`, `ucp_*`, `ucc_*` | Open MPI + UCX + UCC (`libmpi.so`, `libucp.so`, `libucc.so`) | Open MPI `5.0.3+`, UCX `1.16+`, UCC `1.3+` | Native CUDA/ROCm GPU-aware transport, GDRCopy, and UCC GPU-offloaded collectives |
| `fi_send*`, `fi_tsend*`, `fi_cq_read*` | libfabric (`libfabric.so`) | libfabric `1.20+` (CXI / EFA / Verbs) | Improved GPU RDMA registration caching and Cray Slingshot CXI multi-rail throughput |

## Version Detection Primitives (RDHPCS / WCOSS2 / `spack-stack`)

1. **Resolve the actual loaded `.so` from your binary**:
   ```bash
   ldd ./build/model_exe | grep -E 'mkl|openblas|fftw|hdf5|netcdf|libz|zstd|esmf|kokkos'
   readlink -f /path/to/libfoo.so.N
   ```
2. **Check active `spack-stack` module versions**:
   ```bash
   module list 2>&1 | grep -iE 'spack-stack|intel-oneapi|mkl|fftw|netcdf|hdf5|zlib|esmf'
   ```
3. **Check whether FFTW/zlib/OpenBLAS was built with AVX2/AVX-512**:
   ```bash
   nm -D /path/to/libfftw3.so | grep -iE 'avx2|avx512' | head -n 10
   ```
4. **NetCDF-Fortran pairing check** (Fortran wrapper must match the C library):
   ```bash
   nc-config --version
   nf-config --flibs
   ```

5. **Inspect MPI, UCX & GPU-aware capabilities**:
   ```bash
   # MPICH / Cray MPICH
   mpichversion 2>/dev/null || ldd ./build/model_exe | grep -iE 'mpi|ucp|ucc|fabric|gtl'
   # Open MPI + UCX / CUDA / ROCm support
   ompi_info --parsable --all 2>/dev/null | grep -E 'mpi_built_with_cuda_support|opal_built_with_rocm_support|pml:ucx|coll:ucc'
   ucx_info -v 2>/dev/null | head -n 5
   ```
