# HPC Fortran optimization plan and review

Before running new measurements or editing code, present one **Optimization
Plan**. Reuse it on resume. Update the plan when evidence changes the order,
and record the reason. For diagnosis-only work, scope the plan to inspection
and profiling. Follow any existing project or scheduler approval requirements.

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

- **Scope and order** — name the workload, target subroutines, host/GPU or MPI
  configurations, candidate changes, and why the order makes sense. Label
  unmeasured bottlenecks and expected benefits as hypotheses.
- **Evidence and acceptance** — record input size, timing boundaries, compiler
  and full flag set (including `-fp-model`/fast-math state, bounds-check state,
  and arch target per `library/compiler-and-vectorization.md`), real-kind
  parameters (`iso_fortran_env` `real64` vs legacy `real*8`), hardware,
  ranks/threads/placement, MPI binding (`mpi_f08` vs `mpif.h`), repeats, and
  timing variability. Name the reference results and tolerance, and state
  the performance target or minimum improvement worth keeping.
- **Review cadence** — present one review at session completion by default.
  Use a user-selected batch or milestone cadence when provided. Report a
  blocker when a decision is needed and combine the last checkpoint with the
  final review if they coincide.

Include a Mermaid diagram adapted to the work:

```mermaid
flowchart TD
    A["Agree on workload and acceptance checks"] --> B["Capture baseline and profile"]
    B --> C["Choose one evidence-backed change"]
    C --> D{"Correctness and IEEE 754 checks pass?"}
    D -->|No: revise or revert| C
    D -->|Yes| E["Rebenchmark the same workload"]
    E --> F["Keep or revert based on evidence"]
    F --> G["Report at the review boundary"]
```

The baseline fixes the comparison scope. Profiling determines what to change
first. Verify correctness before comparing speed, and repeat the checks after
tuning changes the implementation.

## Checkpoint and final report

- **What changed** — outline the kept changes, affected targets, and profile
  evidence that motivated them. Summarize rejected experiments only when useful.
- **Benefit achieved** — show baseline and candidate elapsed times, repeats and
  spread, and their ratio under matching conditions. Call out changed
  configurations (array order, data-clause structure, message aggregation)
  and remaining performance costs. Use the original baseline for the final totals.
- **Precision and correctness** — give the IEEE 754 mode and tested backends
  (host-only build mandatory when GPU directives changed), ranks or thread
  layouts, and observed errors against relevant tolerances. Identify missing
  evidence and link the test logs or output comparisons.
- **Future considerations** — group repeat findings, capture tradeoffs, and
  list the next evidence-backed opportunities.
- **Review decision** — state what was kept, what remains blocked, and any
  decision needed. Label unavailable measurements explicitly.

Keep profiler traces and raw timings in the project's existing artifact
locations. When working inside ChiefPort, use its pending campaign review as
the same reporting boundary and add these workload-specific results to it.
Record reusable validated Fortran findings through the existing ChiefPort tool
(`perf_tip`); repeated C++/Kokkos findings belong to `hpc-cpp-perf`.
