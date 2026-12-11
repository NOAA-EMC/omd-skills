# Port session document templates

Fill these outlines with the active project's facts. Replace placeholders and
link files relative to the session folder when practical. Create the documents
in workflow order. Keep requirement and task IDs stable as the plan changes.

## spec.md

- **Scope and outcome** · Name the workload, target platforms, and behaviors in scope.
- **Requirements** · Give each requirement an ID such as `FR-001`. Describe the
  behavior to preserve and include important edge cases, inputs and outputs.
- **Success criteria** · Give each a stable `SC-001` ID. Specify the reference,
  metric, threshold, workload and tested configuration. Record how to verify
  criteria ChiefPort cannot evaluate directly.
- **Assumptions** · Record unknowns that could change scope or acceptance.

## research.md

- **Workload and evidence** · Link the profile window, trace and source used to
  identify candidates. Distinguish measurements from hypotheses.
- **Ordering decisions** · Use `D-001` IDs. For each, record the decision,
  evidence, rationale, alternatives considered and affected requirements.
- **Recommended queue** · Give the order, dependencies, work that can proceed
  in parallel and unresolved prerequisites. Resolve blocking questions
  before committing to the plan.

## plan.md

- **Inputs** · Link the spec and research. Record toolchain, backends, workload,
  strict floating-point controls, and any shared data layout or interface.
- **Execution** · Draw the actual work in Mermaid. For each step, list kernels,
  owned paths, dependencies, independent checks, and integration points.
  Reference the relevant research decision and success criteria.
- **Validation and review** · Identify the review cadence and when to rerun
  the full workload. Link the quickstart and execution tasks. If a shared
  interface needs its own contract, link it here.

## quickstart.md

Record prerequisites and the exact input or fixture. For baseline, correctness
and benchmark runs, provide the command from the project root, configuration,
expected outcome, and the resulting artifact path. Link each verification to
its criterion. Label an unrun command or unavailable environment explicitly.

## tasks.md

Use one checkbox per action in the approved plan. Include the file paths,
dependencies, and the criterion for verification tasks. Keep setup and shared
prerequisites ahead of dependent kernels, and make integration explicit.

```text
- [ ] T001 Establish the shared layout in <path>; verify offsets in <test path>.
- [ ] T002 [P] Port transport in <source path> and add its reference test in <test path>. Depends on T001.
- [ ] T003 [P] Port boundary handling in <source path> and add its reference test in <test path>. Depends on T001.
- [ ] T004 Verify transport against SC-001 and record accepted evidence. Depends on T002.
```

Mark an edit or test task complete only after its own completion condition.
Use ChiefPort's accepted evidence to close the linked verification task if it
also meets the spec target. Leave failed or unverified checks open. ChiefPort's
kernel checklist remains available as a separate progress view.

## Checkpoint and final reports

- **What changed** · Summarize completed task IDs and affected files.
- **Measured benefit** · Give comparable baseline and current measurements
  under the same workload. Show tradeoffs and run variability when available.
- **Precision and acceptance evidence** · For each relevant criterion, report
  the observed value, target, and evidence location. Use **Passed**, **Failed**,
  **Unverified**, or **Deferred** with a reason. Include ChiefPort's results
  for mapped metrics and cite separate evidence for other criteria.
- **Future considerations and decision** · Summarize unresolved risks,
  deferred work, and the decision needed at this boundary.

A checkpoint covers work since the prior review. The final report reconciles
all criteria, including open, failed and deferred work, and links supporting
evidence. Keep raw logs in their existing artifact directories.
