# Pattern: Graph and execution overhead

**Signals:** Many short tasks, long graph-optimization/startup time, repeated graph submission, or unexpected `.values`, `.load()` or `.compute()` on large arrays. Confirm using task stream, graph/task counts and measured timing; not all idle time is scheduler overhead.

**Changes:** Select data early; use Dask/Xarray operations and coarser appropriate chunks instead of Python per-element tasks. Combine related outputs only if gathered results fit client memory. Use bounded batches or partitioned output for larger results. Persist reused intermediates only with a worker-memory budget; persist can prevent later pushdown. Prefer Dask-aware functions and `apply_ufunc(dask="allowed")`; use `parallelized` for functions that cannot accept Dask arrays. Avoid graph-internal APIs or disabling optimization without evidence.

**Verify:** Compare graph size, task duration and end-to-end time; check peak worker and client memory, lazy boundaries, values and output metadata. A large graph may be justified by the data and algorithm; don't infer improvement solely from fewer tasks.
