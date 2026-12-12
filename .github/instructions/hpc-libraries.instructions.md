---
description: NWS Office of Modeling and Development - HPC Scientific Libraries (ESMF, PIO, NetCDF, Zarr)
applyTo: "**/*.{f90,F90,f,for,ftn,cpp,hpp,c,h,cc,hh,cxx,hxx,py}"
---

# Scientific Library Standards: ESMF, PIO, NetCDF, and Zarr

Apply the sections for libraries already used by the project or selected for the workload. Verify APIs against the installed versions and apply the [EE2 review gate](ee2-review-gate.instructions.md) for operational delivery.

## 1. Earth System Modeling Framework (ESMF)
* **Official Documentation Reference:** [ESMF Reference Manual](https://earthsystemmodeling.org/docs/release/latest/ESMF_refdoc/)
* **Return Codes:** EVERY call to an ESMF API must include and check the return code (e.g., `rc=rc`). Immediately catch and handle non-zero return codes using the project's ESMF logging and error propagation conventions.
* **Data Hierarchies:** Respect the ESMF hierarchy: `ESMF_State` contains `ESMF_Field`s, which are built on `ESMF_Grid`s or `ESMF_Mesh`es. Do not bypass the State to pass raw arrays between coupled components.
* **Time Management:** Use `ESMF_Time` and `ESMF_TimeInterval` at ESMF coupling boundaries, preserving the configured calendar.

## 2. ParallelIO (PIO)
* **Official Documentation Reference:** [ParallelIO (PIO) C/Fortran API Documentation](https://ncar.github.io/ParallelIO/)
* **Initialization:** Ensure the PIO subsystem is correctly initialized with the communicator (`PIO_init`) before any read/write operations occur.
* **Decomposition:** Explicitly define the I/O decomposition (`PIO_initdecomp`) mapping the compute tasks to the I/O tasks.
* **Writing Data:** Use `PIO_write_darray` for distributed arrays. Avoid gathering large distributed arrays onto one rank when memory or I/O measurements show it is a bottleneck.

## 3. NetCDF (Parallel / HDF5 Backend)
* **Official Documentation Reference:** [NetCDF-C Users Guide](https://docs.unidata.ucar.edu/netcdf-c/current/) & [NetCDF-Fortran Library User's Guide](https://docs.unidata.ucar.edu/netcdf-fortran/current/)
* **Format:** Use the file format and features supported by the project and its consumers.
* **Parallel Access:** When multiple MPI ranks need parallel access and the installed library supports it, use the parallel API (`nc_open_par` or `nf90_open` with the `MPI_Comm` and `MPI_Info` arguments).
* **Collective vs. Independent I/O:** Explicitly set the parallel access mode (`nc_var_par_access`). Choose collective or independent access based on library constraints and representative workloads.
* **Compression:** Use deflation (`nc_def_var_deflate`) when the output contract and measurements support it to save `$DATA` and `$COMOUT` disk space, ensuring chunking (`nc_def_var_chunking`) is optimized for the typical read-pattern.

## 4. Zarr (Cloud & Distributed Storage)
* **Official Documentation Reference:** [Zarr Storage Specification](https://zarr.readthedocs.io/)
* **Parallel writes:** `compute=False` defers data writes and offers no coordination between writers. Assign disjoint destination chunks to writers, accounting for shards when used. Serialize overlapping writes and metadata updates or use coordination supported by the installed library and storage backend. Initialize shared metadata before launching independent region writes.
* **Chunking:** Choose chunks for the access pattern, storage backend, worker memory, and write ownership. Measure representative reads and writes.
* **Metadata:** Consolidate metadata after writes complete when the store version and client support it. Check the readers' compatibility and coordinate metadata updates through one writer.

## 5. NCEPLIBS (w3emc, bacio, sp, g2c)
* **Official Documentation Reference:** [NCEPLIBS GitHub Organization Docs](https://github.com/NOAA-EMC/NCEPLIBS)
* **BACIO (Binary I/O):** Use NCEP `bacio` routines for bitwise byte swapping and asynchronous block I/O tasks when dealing with legacy raw observational streams.
* **W3EMC (Time/Grid Utilities):** Rely on `w3emc` subroutines for operational time conversion, GRIB mapping, and standard spectral filtering tasks rather than reinventing custom algorithms.
