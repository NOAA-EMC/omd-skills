# Pattern: Worker configuration and scaling

**Signals:** Idle workers, heavy transfer, spill, process contention or poor scaling. Examine task durations, memory, network transfers, CPU utilization, BLAS/OpenMP threads and allocation limits. A scheduler bottleneck is a hypothesis until measurements support it.

**Changes:** Tune worker processes, threads, per-worker memory and local spill paths within the allocation; account for the GIL, native-library threading and serialization. Limit BLAS/OpenMP oversubscription when appropriate. Improve locality and task granularity; do not assume adding workers will improve performance. Use site-supported scheduling and do not submit jobs without authorization.

**Verify:** Compare identical input and output across selected worker counts and configurations, reporting resources, wall time, peak memory, spill and transfers. Separate startup and job-queue wait from compute, and describe strong versus weak scaling. Validate numerical and output behavior.
