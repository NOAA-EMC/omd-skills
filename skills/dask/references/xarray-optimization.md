# Xarray and Dask optimization

Use this workflow for model output, observation matching, regridding, and verification. Optimize the complete workload using representative files, grid geometry, time ranges, masks and variables. Preserve lazy execution and public API behavior unless explicitly requested otherwise.

## 1. Baseline and identify the bottleneck

- Record Python, Dask, distributed, Xarray and backend versions; hardware, storage, scheduler, worker processes, threads and memory limits; data dimensions, dtype, on-disk chunks, Dask chunks and input selection. Compare identical workloads, including I/O and output writes.
- Measure end-to-end wall time and peak worker memory; inspect task counts, dashboard task stream and memory plots, spilling, transfers, scheduler overhead, CPU utilization and I/O. Warm and cold cache behavior can differ. Use a distributed performance report when available; do not invent metrics or claim improvement without measurements.
- Establish a small eager reference and representative scalable baseline. Identify whether the bottleneck is file access, task overhead, rechunking, shuffles, memory, computation, or data movement before changing code.

## 2. Choose chunks for the actual operation

- Inspect each variable’s `.data.chunks` when available, dtype and storage chunk metadata first. `ds.chunksizes` can raise `ValueError` if variables have inconsistent chunks along a shared dimension. Unify chunks only if an operation needs it, after estimating the cost and memory impact of rechunking. `open_mfdataset` evaluates initial chunks per file; inspect the resulting graph and chunks, particularly across file boundaries.
- Select only necessary variables, time, levels and geographic region early, before expensive transformations. Account for coordinate conventions and masks. Design chunk shapes around reduction axes, spatial operations and file layout; align with storage chunk boundaries or integer multiples where practical.
- Estimate uncompressed bytes per chunk (product of dimensions times dtype size), multiplied by live inputs, outputs, temporaries and concurrent tasks. Leave headroom for unmanaged memory and other worker overhead. A typical starting range is tens to hundreds of MiB, but measure; avoid tiny tasks and chunks too large for workers.
- Rechunk deliberately and sparingly: assess the graph, memory, transfer volume and storage I/O before and after. A large cross-axis rechunk may require a staged on-disk rewrite; align output Zarr chunks and ensure workers do not concurrently write overlapping chunks.

## 3. Preserve lazy and efficient graphs

- Prefer Xarray/Dask built-in operations and reductions, vectorized expressions, and existing optimized libraries over Python loops or per-element delayed tasks. Avoid calling `.values`, `np.asarray`, `.compute()` or `.load()` on large lazy arrays in library code; coordinate access and some backend operations can also trigger reads. Compute explicitly at an application boundary.
- Compute related outputs together when beneficial to share common work and all results fit in client memory. Otherwise use bounded batches or write partitioned output without gathering it; batching can recompute shared work. Persist only reused intermediates that fit comfortably in aggregate worker memory; keep the returned object, monitor worker memory and spill, and release it when finished. `persist` schedules computation and can block later optimization.
- Prefer Xarray methods or native Dask-aware functions; when wrapping a Dask-aware function with `xr.apply_ufunc`, use `dask="allowed"`. For NumPy functions that cannot operate on Dask arrays, use `dask="parallelized"` with explicit core dimensions and appropriate output dtypes, sizes and metadata. Core dimensions often must be a single chunk unless rechunking is explicitly allowed; estimate memory before allowing it. Use `xr.map_blocks` for functions that need Xarray objects, with an explicit template when output metadata cannot be inferred. Check that block-local operations do not require neighboring chunks; use overlap-aware methods for stencils.
- Inspect graph size and task duration. Prefer documented high-level collection APIs and let Dask optimize by default. Consider `dask.optimize` or custom graph rewrites only after profiling demonstrates a need; verify graph sharing and correctness across supported versions. Avoid disabling optimization globally or depending on internal graph structures.

## 4. Scientific data and cluster considerations

- For regridding, separate weight construction from application. Reuse weights only when source and target grid coordinates, bounds, masks, method, periodicity and relevant library settings match. Determine whether weights are distributed or replicated and measure memory on each worker. Avoid hidden coordinate computation and serial regridders on distributed data when the selected library supports an appropriate parallel path.
- For NetCDF/HDF5 and GRIB, check backend concurrency and file-locking behavior for the specific library, filesystem, and deployment; test representative multifile reads. Object stores need suitable fsspec backends, access permissions, and request-aware chunking. Avoid assuming a given engine or that a format supports arbitrary concurrent writes.
- Configure worker processes, threads, memory limits, local spill storage and BLAS/OpenMP thread counts to fit the allocated cores and memory. Account for scheduler overhead and data transfer across nodes. Use the site-supported scheduler integration and follow local policies.

## 5. Verify and report

- Compare values to an eager or established reference with scientifically justified tolerances; check coordinates, dimensions, units, NaN/mask behavior, calendars and encodings. For conservative regridding, validate the appropriate area-weighted integral and distinguish intensive from extensive quantities. Reductions may differ slightly due to floating-point ordering.
- Test small and representative datasets, multiple chunk layouts and any supported schedulers/backends relevant to the change. Report baseline and modified wall time, peak memory, task count, dataset and worker configuration, numerical differences and limitations. Do not generalize a single benchmark to all grids or machines.
