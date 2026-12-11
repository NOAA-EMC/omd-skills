# Dask/Xarray performance optimizer

Use this workflow for performance-sensitive scientific Python pipelines, including arrays, Xarray, regridding, model output and verification. It routes by evidence and loads only relevant patterns.

## 1. Scope and guardrails

Identify workload and public contract: inputs, dimensions, variables, units, coordinates, masks, calendar, dtype, output format, laziness, tolerances and conservation requirements. Record supported Dask/Xarray/backend versions and hardware, storage, worker allocation and memory constraints. Preserve APIs and dependencies unless the user authorizes a change. Follow the project’s supported Python versions, formatter, type checking and test conventions. Do not submit scheduler jobs without authorization.

Present the [opening plan](optimization-reporting.md#opening-plan), including
the Mermaid workflow and why the stages run in that order, before new
measurements or edits. Preserve the workload contract if priorities change.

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

Load one to three patterns most strongly supported by evidence per pass; investigate multiple causes if needed. Each pattern specifies confirmation, potential changes and verification. Consult [Xarray optimization](xarray-optimization.md) for scientific details.

## 3. Baseline, change, verify

1. Run an authorized representative baseline and an independently checkable small reference. Include data selection, weight generation, I/O and writes in the stated timing scope; record worker configuration, chunk layout, versions, graph/task counts, elapsed time and peak worker memory where available. Distinguish warm and cold caches. If a representative run cannot be made, report the limitation and hypotheses.
2. Change the most likely bottleneck with a focused diff. Inspect and compare representative graph/chunk layouts; avoid unconditional low-level optimizer rewrites and premature persistence.
3. Re-run the same workload. Hold configuration fixed except for the settings under test. Compare values, missing masks, coordinates, units, dimensions, metadata, output and laziness using scientifically justified tolerances. Test multiple chunk layouts and relevant scheduler/backends; verify appropriate area-weighted integrals for conservative regridding. Report timing, peak memory, task counts, scientific differences and uncertainty. Do not claim speedup from static inspection. A verified pass is not convergence: continue to Section 4.

## 4. Rerun until convergence

Fixing the dominant bottleneck routinely exposes the next one, so a fresh pass on the changed code commonly finds further actionable optimizations. Unless the user asks for a diagnosis, review, or a single pass, repeat Sections 2–3 on the resulting code until convergence or a stopping condition below applies. Record any user-specified pass, time, or cost budget in Section 1 and respect it.

Each additional pass:

1. Treat the previous pass’s verified result as the new baseline. Re-choose the evidence entry point from the current code and measurements rather than continuing the previous pass’s pattern list, and load the one to three patterns the new evidence supports.
2. Keep a pass ledger for the summary: pass number, entry point and evidence, bottleneck, change applied, verified delta in timing, memory and task counts with the scientific-equivalence result, and status (`kept`, `rejected`, or `blocked`). Do not re-propose a fix already applied or rejected in an earlier pass unless new evidence contradicts that pass’s result, and state the contradiction explicitly.
3. Apply one focused change per pass and verify it under Section 3 before starting the next pass. If a change regresses the primary metric beyond run-to-run variability or breaks scientific equivalence, revert it, record it as `rejected`, and do not reapply it in the same form in a later pass.

Where the client supports subagents and the pass decomposes into independent evidence areas, workers may investigate those areas in parallel under [optimizer subagents](performance-subagents.md). The lead still owns the baseline and verification benchmarks, applying each change, the pass ledger, and the convergence call; a delegated pass is clean only when every assigned area returned no actionable finding, with uncovered areas reported as limitations.

Convergence is a complete pass — entry point checked, matched patterns loaded, hypotheses tested against the available measurements — that finds no new actionable optimization and applies no change. An actionable optimization is evidence-backed and expected to materially improve the stated metric beyond measurement variability without unacceptable memory, scientific, or API risk. Unmeasured hypotheses, improvements within run-to-run variability, and findings that need unavailable data or authorization are remaining hypotheses or limitations to report, not reasons to start another pass. Do not claim the workload is fully optimized in absolute terms; claim only that no actionable optimization was found under the stated evidence, workload, and budget.

Stop before convergence, and report the reason instead of claiming convergence, when: the user’s pass, time, or cost budget is exhausted; the next step needs authorization, such as a scheduler submission, a dependency or public-API change, or representative data that is unavailable; or the same bottleneck recurs and a fix oscillates with an earlier pass — keep the best verified configuration from the ledger and report the oscillation as blocked.

The final report includes the pass ledger, the total delta against the original baseline (not only the last pass), the evidence checked in the final clean pass, and any remaining hypotheses or blockers. If the user requested a single pass, label the findings as first-pass only and state that the rerun loop was not run.

Use the [checkpoint and final report](optimization-reporting.md#checkpoint-and-final-report)
for user-facing output. Keep the ledger current between review boundaries.
