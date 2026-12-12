# ParallelIO (PIO)
* **Official Documentation Reference:** [ParallelIO (PIO) C/Fortran API Documentation](https://ncar.github.io/ParallelIO/)
* **Initialization:** Ensure the PIO subsystem is correctly initialized with the communicator (`PIO_init`) before any read/write operations occur.
* **Decomposition:** Explicitly define the I/O decomposition (`PIO_initdecomp`) mapping the compute tasks to the I/O tasks.
* **Writing Data:** Use `PIO_write_darray` for distributed arrays. Avoid gathering large distributed arrays onto one rank when memory or I/O measurements show it is a bottleneck.

## NetCDF (Parallel / HDF5 Backend)
* **Official Documentation Reference:** [NetCDF-C Users Guide](https://docs.unidata.ucar.edu/netcdf-c/current/) & [NetCDF-Fortran Library User's Guide](https://docs.unidata.ucar.edu/netcdf-fortran/current/)
* **Format:** Use the file format and features supported by the project and its consumers.
* **Parallel Access:** When multiple MPI ranks need parallel access and the installed library supports it, use the parallel API (`nc_open_par` or `nf90_open` with the `MPI_Comm` and `MPI_Info` arguments).
* **Collective vs. Independent I/O:** Explicitly set the parallel access mode (`nc_var_par_access`). Choose collective or independent access based on library constraints and representative workloads.
* **Compression:** Use deflation (`nc_def_var_deflate`) when the output contract and measurements support it to save `$DATA` and `$COMOUT` disk space, ensuring chunking (`nc_def_var_chunking`) is optimized for the typical read-pattern.
