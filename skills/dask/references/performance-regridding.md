# Pattern: Regridding and weight reuse

**Signals:** Repeated setup or coordinate reads, large weight memory, serial application on distributed data, or unexpected eager computation. Measure weight construction and application separately, plus total time and per-worker memory. Check actual library support for lazy and parallel execution.

**Changes:** Reuse weights only when grid coordinates, bounds, masks, method, periodicity and relevant settings match; account for cache provenance and invalidation. Choose a supported parallel application path when appropriate; assess replicated versus partitioned weights and data movement. Avoid hidden coordinate computations where the implementation permits explicit configuration.

**Verify:** Compare weights or mapped values against a trusted reference across masks, boundaries and representative grids. For conservative methods test the applicable area-weighted integral, accounting for intensive/extensive semantics and coverage. Record setup and application time, memory, chunk layout and tolerances.

## Lazy resource lifetime

Identify who owns weights, native handles, and worker caches. Keep them available until dependent computation or writes finish. Confirm what the installed backend can serialize or reconstruct on workers and account for per-worker weight copies. Follow the backend's ownership API when closing resources, including when a computation is canceled or fails. Test a deferred result across the actual process boundary, verify cleanup after success and failure, and exercise worker restart or retries when supported.
