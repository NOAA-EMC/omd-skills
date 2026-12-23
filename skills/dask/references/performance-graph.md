# Pattern: Graph and execution overhead

**Signals:** Many short tasks, long graph-optimization/startup time, repeated graph submission, or unexpected `.values`, `.load()` or `.compute()` on large arrays. Confirm using task stream, graph/task counts and measured timing; not all idle time is scheduler overhead.

**Changes:** Select data early; use Dask/Xarray operations and coarser appropriate chunks instead of Python per-element tasks. Combine related outputs only if gathered results fit client memory. Use bounded batches or partitioned output for larger results. Persist reused intermediates only with a worker-memory budget; persist can prevent later pushdown. Prefer Dask-aware functions and `apply_ufunc(dask="allowed")`; use `parallelized` for functions that cannot accept Dask arrays. Avoid graph-internal APIs or disabling optimization without evidence.

**Verify:** Compare graph size, task duration and end-to-end time; check peak worker and client memory, lazy boundaries, values and output metadata. A large graph may be justified by the data and algorithm; don't infer improvement solely from fewer tasks.

## Nested task execution

**Confirm.** Trace where a worker callable triggers another collection computation, submits futures, or waits for their results. Compare parent and child activity, available worker slots, task submissions, input transfers, and peak memory. A parent that blocks while holding a worker slot can stall child work. Repeated submissions may duplicate data or computation.

**Change.** Build one dependency graph or submit explicit future dependencies from the driver when the work is known in advance. For runtime branching, use the installed scheduler’s supported worker submission and waiting APIs with bounded in-flight work. A deliberately local scheduler can suit a small, bounded operation on worker-local inputs after checking thread use and memory. Keep an intentional boundary when measurements support it.

**Verify.** Exercise the relevant scheduler with a small worker pool, skewed task sizes, and a representative workload. Check progress, output parity, duplicate work, transfer volume, and peak memory. Exercise cancellation and retry if the workflow supports them. A local synchronous run alone cannot establish distributed progress.
