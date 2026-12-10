# Dask/Xarray performance optimizer

Use this workflow for performance-sensitive scientific Python pipelines, including arrays, Xarray, regridding, model output and verification. It routes by evidence and loads only relevant patterns.

## 1. Scope and guardrails

Identify workload and public contract: inputs, dimensions, variables, units, coordinates, masks, calendar, dtype, output format, laziness, tolerances and conservation requirements. Record supported Dask/Xarray/backend versions and hardware, storage, worker allocation and memory constraints. Preserve APIs and dependencies unless the user authorizes a change. Follow the project’s supported Python versions, formatter, type checking and test conventions. Do not submit scheduler jobs without authorization.

## 2. Choose an evidence entry point

- **Dashboard, performance report or benchmark:** Record timing scope, task stream, worker memory and spill, transfers, utilization and I/O evidence. Route observed symptoms using the table below.
- **Source review without measurements:** Trace data reads, chunking, computation, graph boundaries and writes. Label suspected bottlenecks as hypotheses; obtain a representative baseline before asserting a speedup.
- **New pipeline:** Establish workload and output contracts, storage layout, memory budget and anticipated operations; select patterns as design guidance, then measure a working baseline.

| Evidence or code symptom | Load pattern |
| --- | --- |
| Tiny tasks, large graph, many repeated computes or unexpected eager conversion | [Graph and execution](performance-graph.md) |
| Worker tasks call `.compute()`, submit futures, or wait for child tasks | [Nested task execution](performance-graph.md#nested-task-execution) |
| Memory spikes, spill, excessive rechunking, bad spatial/time chunk layout | [Chunks and memory](performance-chunks.md) |
| Slow reads/writes, multifile or object-store overhead | [I/O and storage](performance-io.md) |
| Pivots, joins, or table/array conversions inflate memory or shuffle data | [Reshaping and representation changes](performance-io.md#reshaping-and-representation-changes) |
| Worker idle time, transfers, oversubscription, poor scaling | [Workers and scaling](performance-workers.md) |
| Individual tasks spend time in Python, native numerical code, or allocations | [Python hotspots](performance-python.md) |
| Repeated weight builds, large weights, serial application, or premature cleanup | [Regridding](performance-regridding.md) |
| Paired, weighted, or grouped reductions dominate runtime | [Scientific reductions](performance-reductions.md) |
| Plot preparation, materialization, or rendering dominates runtime | [Plotting](performance-plotting.md) |

Load one to three patterns most strongly supported by evidence; investigate multiple causes if needed. Each pattern specifies confirmation, potential changes and verification. Consult [Xarray optimization](xarray-optimization.md) for scientific details.

## 3. Baseline, change, verify

1. Run an authorized representative baseline and an independently checkable small reference. Include data selection, weight generation, I/O and writes in the stated timing scope; record worker configuration, chunk layout, versions, graph/task counts, elapsed time and peak worker memory where available. Distinguish warm and cold caches. If a representative run cannot be made, report the limitation and hypotheses.
2. Change the most likely bottleneck with a focused diff. Inspect and compare representative graph/chunk layouts; avoid unconditional low-level optimizer rewrites and premature persistence.
3. Re-run the same workload. Hold configuration fixed except for the settings under test. Compare values, missing masks, coordinates, units, dimensions, metadata, output and laziness using scientifically justified tolerances. Test multiple chunk layouts and relevant scheduler/backends; verify appropriate area-weighted integrals for conservative regridding. Report timing, peak memory, task counts, scientific differences and uncertainty. Do not claim speedup from static inspection.
