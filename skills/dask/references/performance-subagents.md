# Optimizer subagents

Optional delegation for the [performance workflow](performance-workflow.md),
used inside its rerun-until-convergence loop. Delegate only when the user
requests subagents, or the client supports them and a pass decomposes into
two or more independent evidence areas or file sets. An explicit user request
counts as opt-in. When subagents are unavailable, or the work is a single
clear bottleneck, the lead runs the pass inline; record that fallback in the
final report.

## Choose the work

Parallel-safe work is read-only investigation: one worker per evidence area
(chunks and memory, I/O and storage, graph and execution, workers and
scaling, Python hotspots, reductions, regridding, plotting, or a disjoint
set of source files), analysis of a dashboard or performance report, and the
area sweep of a convergence pass.

Serial-only work stays with the lead:

- representative baseline and verification benchmarks — concurrent runs on
  the same machine or allocation distort timing and memory, so the lead
  queues measurement runs; concurrent results are hypotheses, not comparable
  measurements;
- applying the one focused change per pass, updating the pass ledger, and
  deciding kept versus rejected and convergence versus blocked.

Only group areas whose evidence and files are independent. If two areas
share the bottleneck or the files to change, sequence them or investigate
inline instead of dispatching both.

## Worker handoff

Give each worker a scoped packet: the Section 1 scope and guardrails
unchanged (workload contract, versions, hardware and memory constraints,
authorization limits), the current baseline (timing scope, worker
configuration, chunk layout, elapsed time, peak memory, task counts), the
relevant ledger entries (applied, rejected, and blocked findings), the
assigned area and files, the matched pattern file(s) to load, and the exact
question to answer. Workers load only their matched pattern.

Workers investigate read-only by default and propose a focused change; they
edit files only when the lead explicitly assigns disjoint file ownership.
No worker submits scheduler jobs, starts clusters, or changes dependencies
or public APIs beyond the authorization the lead was given, and no worker
runs a representative benchmark concurrently with another on the same
allocation. Return: evidence and exact commands or report artifacts,
bottleneck, pattern used, proposed change, expected effect on the primary
metric, memory and scientific-equivalence risks, the verification the lead
should run, and blockers. If a worker finds an overlapping edit, a shared
bottleneck, or a deviation from its assignment, it returns the blocker
instead of editing shared code.

## Integrate and verify

The lead owns integration. Merge worker findings, deduplicate them against
the pass ledger, and select the most likely bottleneck for the pass. Apply
that one change — integrating a worker patch if one was assigned — then
re-run the Section 3 verification serially on the integrated tree and
record the result in the ledger. If workers produced patches for disjoint
files, integrate and benchmark them one at a time so each becomes its own
pass. Where practical, the verification run is done by the lead or a
different worker than the proposer, and a worker-supplied measurement is
accepted only when its timing scope and configuration are documented,
comparable, and were not collected concurrently.

A delegated convergence pass is clean only when every assigned area
returned no actionable finding; areas that were not assigned or not covered
are limitations in the final report, not a clean result. The lead makes the
convergence, budget-exhaustion, and blocked calls from the merged ledger —
a worker finding alone never declares convergence.
