# Pattern: Library Version & `spack-stack` Backend Check

**Scope**: `[Both]` — Applies when profiling points inside a third-party DSO (`.so`) rather than OMD application Fortran code.

## When to apply

- **CPU profiling signals (`perf report`)**: A high percentage of samples appears in an external `.so` DSO (`libmkl_*`, `libopenblas`, `libfftw3`, `libhdf5`, `libnetcdff`, `libz`, `libzstd`, `libesmf`).
- **GPU profiling signals (`nsys` / `ncu`)**: Dominant kernel time is inside `cublas`/`cufft`/`rocblas`/`kokkoskernels` rather than user kernels.

## Why this is slow

Before rewriting application code, check whether the active `spack-stack` module or system library is simply missing ISA-specific optimizations (AVX2/AVX-512 microkernels, `zlib-ng`, parallel HDF5/NetCDF-4 chunking, or newer GPU math libraries). Upgrading or switching the linked module often delivers 2-5x speedups with zero application code risk. The Fortran-specific wrinkles: the NetCDF-Fortran wrapper must match its NetCDF-C library, ESMF must be built with the same compiler/flags/MPI binding as the application, and FFTW's Fortran interface (`dfftw_*`) takes the plan wisdom of the C library it links.

## The fix

1. **Identify the hot symbol and DSO** from `perf report` or `nsys stats`.
2. **Look up the symbol** in `references/library-versions.md`.
   - Match found -> proceed to Step 3.
   - No match -> this pattern does not apply; continue profiling inside the caller or library configuration (e.g., NetCDF chunking/deflate level, FFTW plan flags/`FFTW_MEASURE`, BLAS thread count vs. OpenMP threads).
3. **Detect the installed version and build features** using the primitives in `references/library-versions.md` (`ldd`, `readlink -f`, `module list`, `nm -D`, `nf-config`).
4. **Report the exact gap** (installed version / build flags vs. recommended `spack-stack` minimum) rather than blindly prescribing `apt`/`pip` commands - HPC upgrades depend on RDHPCS/WCOSS2 `spack-stack` module environments.

## Verification

- Re-run `ldd` / `module list` to confirm the updated library is linked.
- Re-run the identical `perf` or `nsys` workload and compare DSO runtime share and wall-clock time.
- Verify numerical output under strict IEEE 754 checks (`library/fp-repro-checks.md`) - BLAS version changes legitimately move last bits.

## Presenting this to the user

- State the exact gap clearly:
  - `Hot symbol`: `<symbol> (<dso>)`
  - `Installed`: `<detected version / missing ISA flags>`
  - `Recommended`: `<minimum version / build option>`
  - `Why`: `<specific missing optimization>`
- If the installed version already meets or exceeds the minimum, state that explicitly (`Library version check: OK`) and redirect immediately to caller-level profiling (e.g., batching small GEMMs into one `DGEMM`, tuning NetCDF chunk sizes, eliminating redundant library calls per column).
