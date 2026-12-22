# Dask and Xarray optimization plan and review

Before new measurements or edits, present one **Optimization Plan**. Keep it
with the existing workflow record and explain revisions when evidence changes
priorities. For diagnosis-only work, plan inspection and evidence collection.

## Session artifacts

For a new workflow, use the ChiefPort `artifact_dir` when the server provides
one. Otherwise run `omd-skills session "short name" --project .` and use the
returned folder under `.omd/sessions/`. Reuse it on resume. Save the Mermaid
plan and ordering rationale to `plan.md`, evidence and alternatives to
`research.md`, and reproducible commands or prerequisites to `quickstart.md`.
Save user-facing summaries as numbered checkpoint Markdown files and a final
`report.md`. When ChiefPort contributes files to a shared folder, reference
its `chiefport-*.md` outputs in the combined review.

## Opening plan

- **Scope and order** — name the dataset, computation, output, and suspected
  bottlenecks. Explain the proposed order and label unmeasured assumptions.
- **Evidence and acceptance** — state the timing boundary through
  materialization or writing, including cache conditions, scheduler, workers,
  chunking, storage, run count, memory budget, and primary success metric.
  Define which values, tolerances, coordinates, masks, units, dimensions,
  dtypes, metadata, and laziness must be preserved.
- **Review cadence** — keep a compact pass ledger and report at convergence,
  the agreed budget limit, or a decision that requires user input. Follow an
  explicit user-selected milestone cadence. Combine a final checkpoint with
  the final report when they coincide.

Include a Mermaid diagram adapted to the workload:

```mermaid
flowchart TD
    A["Define dataset and scientific output contract"] --> B["Measure baseline and build reference"]
    B --> C["Select one bottleneck from evidence"]
    C --> D["Change one factor and rerun"]
    D --> E{"Scientific checks pass and benefit exceeds variability?"}
    E -->|No: revert| F["Record pass outcome"]
    E -->|Yes: keep| F
    F --> G{"Continue within budget?"}
    G -->|Yes| C
    G -->|Review due or stop| H["Summarize results and remaining work"]
```

Fix the scientific and timing contracts first so every pass answers the same
question. Measure an identical workload after one focused change so elapsed
time, memory behavior, and scientific differences can be interpreted together.

## Checkpoint and final report

- **What changed** — identify the graph, chunks, compute, scheduling, or I/O
  change and the evidence that justified it.
- **Benefit achieved** — show comparable elapsed times, repeat variability,
  peak worker memory, task counts, and spill or I/O when relevant. Name the
  timing boundary and mark metrics that were not collected. The final report
  compares against the original baseline.
- **Precision and correctness** — report measured differences and tolerances
  and the scientific contract checks actually run. Include relevant coordinate,
  mask, dtype, metadata, laziness, and conservation checks.
- **Future considerations** — group recurring observations and describe
  memory, storage, or scaling tradeoffs and remaining hypotheses.
- **Review decision** — state convergence, first-pass scope, budget stop, or
  the blocker and decision needed. Keep the pass ledger compact and link
  benchmark evidence, run logs, and representative dashboard artifacts.

Record passes as they happen in the ledger. Only present a separate progress
report when the agreed checkpoint or a blocker calls for one.
