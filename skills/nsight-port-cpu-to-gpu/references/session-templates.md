# Port session document templates

Fill these outlines with the active project's facts. Replace placeholders and
link files relative to the session folder when practical. Create the documents
in workflow order. Keep requirement and task IDs stable as the plan changes.

## spec.md

- **Scope and outcome** · Name the workload, target platforms, and behaviors in scope.
- **Requirements** · Give each requirement an ID such as `FR-001`. Describe the
  behavior to preserve and include important edge cases, inputs and outputs.
- **Success criteria** · Give each a stable `SC-001` ID. Specify the reference,
  metric, threshold, workload, tested configuration, and local verification
  procedure for each criterion.
- **Assumptions** · Record unknowns that could change scope or acceptance.

## research.md

- **Questions and evidence** · State what the research must resolve. Describe
  the baseline revision, workload, profile window, input, backend, compiler and
  numerical reference. Link source and measurements, explain what they observe,
  and identify gaps that limit each conclusion.
- **Candidate and dependency map** · For each material candidate, identify the
  kernel or file, its role, producers and consumers, shared state or layout, and
  its available reference test. Say how those constraints affect order and give
  a concrete reason for each deferred candidate.
- **Ordering decisions** · Give major decisions their own `D-001` sections.
  Explain the options, the evidence that distinguishes them, the selected
  tradeoff, and what new evidence would change the decision. Link associated
  requirements or criteria. Use prose where a table would hide the reasoning.
- **Recommended queue and open questions** · Draw the dependency graph. Explain
  the critical prerequisites, independent work and integration point. For each
  unresolved question, name the check that would answer it and the task or
  claim it blocks. Resolve blockers before approving the affected work.

## plan.md

- **Opening plan and inputs** · Record the questions, evidence to collect, and
  review boundaries before naming targets. After research, link the settled
  scope, baseline revisions, toolchain, backends, workload, floating-point
  controls and shared interface contracts.
- **Execution graph and work packages** · Draw the actual kernels and files in
  Mermaid. Describe each material step in prose. Give its prerequisite,
  objective, owned source and test paths, implementation sequence, expected
  output, and criterion-linked checks. Cite the research decisions that justify
  the order. Use the same task IDs as the checklist.
- **Parallel work and integration** · Describe what every branch needs at
  dispatch, what it hands back, who owns shared files, and where branches join.
  Specify separate worktrees and outputs, the merge or integration order, and
  which checks rerun on the combined revision. Name the changes that would
  invalidate another branch's evidence or require reapproval.
- **Validation and review** · State which evidence must exist at each approval
  boundary, what can proceed after approval, and how to resume an interrupted
  step. Link the exact procedures in the quickstart and the execution tasks.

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
Close verification tasks when recorded project evidence meets the spec target.
If a ChiefPort campaign is linked, cite any accepted evidence that meets that
same target. Leave failed or unverified checks open.

## Checkpoint and final reports

- **What changed** · Summarize completed task IDs and affected files.
- **Measured benefit** · Give comparable baseline and current measurements
  under the same workload. Show tradeoffs and run variability when available.
- **Precision and acceptance evidence** · For each relevant criterion, report
  the observed value, target, and evidence location. Use **Passed**, **Failed**,
  **Unverified**, or **Deferred** with a reason. Cite the matching ChiefPort
  results for linked metrics when available.
- **Future considerations and decision** · Summarize unresolved risks,
  deferred work, and the decision needed at this boundary.

A checkpoint covers work since the prior review. In the final report, explain
the end-to-end change, major deviations from the plan, and why the final design
was selected. Describe the measured comparison so another reader can interpret
it, including revisions, configuration, sample count and variability when
available. Explain the costs alongside the gains. Distinguish measured resource
usage from estimates or declared workspace.

Reconcile every criterion with its tested scope, method, observed result, and
evidence. Distinguish project runs, CI checks, and cited results from other
sources. Explain how far each result applies and what evidence would close open
items. Tie follow-up work to the specific risk or unresolved criterion. Keep
raw logs in their existing artifact directories.
