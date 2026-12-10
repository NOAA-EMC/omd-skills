# Pattern: Python task hotspots

Use when representative Dask tasks are slow and evidence points to the function executing inside a task. The task stream identifies costly tasks but does not by itself explain time within them. Distinguish client-side graph construction, scheduler overhead, worker execution, native kernels, memory allocation, serialization and I/O before choosing a fix.

## Confirm the bottleneck

1. Capture a Dask dashboard or performance report for a representative end-to-end workload. Identify expensive task types and the worker processes running them; account for startup, scheduling, transfer, memory spill and I/O. If a distributed dashboard is unavailable, use an appropriately sized reproducible local workload and state the limitation.
2. Profile a representative function with representative data and chunk size in an isolated local run, or profile the relevant worker using tools and permissions available on the system. `cProfile` measures Python call time, while a suitable sampling profiler can reveal worker stacks; native-extension and subprocess visibility depends on profiler and options. A client-only profile can primarily show waiting and must not be treated as a worker profile. Check profiler documentation and site policy before attaching to processes.
3. Measure peak process memory and, where useful, Python allocations; tools such as `tracemalloc` do not account for all NumPy/native allocations or memory in other worker processes. Separate compilation warm-up, cache state, I/O and profiling overhead from steady-state timings.

## Targeted changes

- Prefer the existing algorithm or a better one based on measured cost. Replace costly Python element loops with appropriate Xarray/Dask/NumPy operations or a compiled kernel when supported; estimate broadcast shapes, temporary memory and chunk compatibility before vectorizing. Preserve coordinate alignment, masking, units and dtype.
- Move invariant setup out of repeated tasks when lifecycle and input semantics permit. Cache only reusable results with correct keys, explicit invalidation and bounded memory; account for per-process caches and avoid persisting unbounded arrays on workers. Avoid caching nondeterministic or mutable results without a safe contract.
- Use generators or streaming when the consumer can process incrementally; avoid materializing an entire stream later. Consider threads versus processes based on whether the measured operation releases the GIL, transfer costs and backend thread safety. Do not introduce asyncio into an existing scheduler or event loop without establishing a supported integration.

## Implementation and verification

- Follow the repository’s supported Python versions, existing formatter, typing, docstring and test conventions. Add or update focused type annotations and documentation when they clarify a modified interface; do not impose a new formatter, strict type checker, packaging tool or fixed coverage threshold. Preserve public API and lazy/eager behavior.
- Make resource ownership explicit and use context managers where the relevant API supports them. Keep worker callables and inputs serializable; avoid capturing large client-side objects in task closures. Use small, meaningful regression tests for changed scientific or resource behavior, including representative chunks, masks and boundary cases.
- Re-run the same end-to-end workload and compare wall time, worker/client peak memory, task counts and scientific results to the baseline. Record instrumentation, environment and uncertainty; distinguish local microbenchmarks from distributed results. If a distributed workload or profiler is unavailable, report the limitation and avoid claiming measured speedup.

## Related general Python guidance

[Python Pro](https://jeffallan.github.io/claude-skills/skills/language/python-pro/) provides broader guidance on types, tests, resource management and packaging. Apply those ideas within the project’s conventions; its blanket tool, coverage and async requirements are not prerequisites of this workflow. This pattern is independently written for scientific Dask/Xarray workloads.

## Native backend handoff

If profiling isolates a C++, Kokkos, or MPI bottleneck, use the `hpc-cpp-perf` skill when available. Pass along the native call site, workload, shapes, dtypes, layouts, backend and thread or rank configuration, and correctness baseline. Measure Python orchestration, conversion or transfer, and native execution separately where instrumentation permits. Account for native threads per active worker task and replicated allocations. Verify any native improvement in the full Python workload.
