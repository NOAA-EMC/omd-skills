# ChiefPort session documents and review

## Folder and ownership

Use one project-local folder `.omd/sessions/NNN-short-name/` for the
whole port. If the allocator command is unavailable on a new project,
create a directory using a lowercase, hyphenated session name and the next
unused number under the project's real `.omd/sessions/` directory. When
allocating directly, reserve the number with exclusive `mkdir` on
`.allocate-NNN`, recheck that no folder uses it, create the session folder,
and remove the reservation. Advance to the next number when a reservation
or folder exists. Keep the allocated path in the session documents. Reuse a
linked folder reported by ChiefPort when resuming.

Write `spec.md`, `research.md`, `plan.md`, `quickstart.md`, `tasks.md`,
numbered `checkpoint-NNN.md` files as reviews come due, and `report.md` at
final review. Register an existing OMD folder on initialization so current
ChiefPort writes its supplement as `chiefport-plan.md`,
`chiefport-tasks.md`, and `chiefport-*.md` review files. Use the returned
paths or tool results to locate them. When resuming a campaign that
ChiefPort originally created itself, its unprefixed filenames may still
be server-managed. Use an `omd-` prefix for any conflicting authored name
and record the mapping in the authored plan. When the installed schema
has no `artifact_dir`, record the ChiefPort ID in the authored plan and cite
tool exports saved in that folder. Keep raw profile data and
test logs in the project's evidence directories and link them with their
tested revision and workload.

## Spec and opening plan

In `spec.md`, identify the workload, target backends and observable
behaviors to preserve. Give each acceptance criterion a stable `SC-001`
ID, reference, metric, threshold, and configuration. Use strict IEEE 754
settings, a project-backed correctness comparison, and scoped CPU and GPU
timings. Keep scientific criteria even when ChiefPort has no matching
metric.

Share `plan.md` at the start with the baseline to capture, profile window,
interface questions, ports under consideration, and approval boundaries.
Mark the queue pending. In `quickstart.md`, record exact commands, required
inputs, prerequisites, expected results and artifact paths as they become
known. Mark unrun commands and unavailable environments.

## Research

Give `research.md` an evidence section, a candidate map, decision sections,
and a proposed queue. Document the baseline revision, named workload, profile
window, backends, flags, reference data, and trace or source locations. Explain
what each measurement observes. Label source-derived hypotheses and identify
what measurement would resolve them.

Map each candidate to its source routine, call sites, producers and consumers,
shared arrays or layouts, available reference checks, and interop constraints.
Classify it as a target, prerequisite, shared utility, or deferred work. Use
stable `D-001` decision IDs and explain alternatives, the evidence that
distinguishes them, and the reason for the chosen order. Compare measured
hotspot order with dependency order. If layout or shared state must change
first, identify the exact consumer and check that makes it a prerequisite.
Show the queue and open questions in a Mermaid dependency graph, with the
check needed to resolve each blocked branch.

## Detailed execution plan and registration

Expand `plan.md` after research. Draw the actual order of routines,
prerequisite and integration files, verification, and parallel branches in
Mermaid. Give each work package its inputs, owned source and test paths,
changes, expected output, completion check, relevant decision and criterion
IDs. List shared interfaces, generated artifacts, build files and timing
resources. Parallel branches need disjoint scopes, independent results and
separate worktrees and build outputs. Name the owner of each shared change,
how branches hand back patches and evidence, where they join, and what must
be verified again on the combined revision. Schedule timing serially on
shared hardware. Only dispatch workers when the workflow authorizes it.

Review the plan before initializing. After approval, create `tasks.md` with
one stable task ID per action, including setup, prerequisite, translation,
integration, verification, and benchmarking. Record dependencies and
criterion IDs. For `init_campaign`, pass supported `artifact_dir`,
`queue_rationale`, `kernel_plan`, `kernel_dependencies`, `kernel_files`,
`parallel_groups`, `checkpoint` and `batch_size` fields. Map project criteria
to `acceptance_criteria` when supported. Current metrics are maximum absolute,
relative or ULP error, CPU speedup, and GPU speedup. Keep any unmapped
scientific criterion in the detailed checklist and report. The mapped queue
contains actual kernel sessions. Setup and integration tasks stay in the
skill's plan and checklist. The same folder used for a single routine can
be passed to `init_session`, which does not take campaign queue fields.

## Checkpoints, final assessment and resume

Close a translation or integration task after its stated checks pass.
Close a verification task only when project evidence satisfies its spec
target. Record the metric, threshold, value, unit, source, tested revision
and configuration. ChiefPort's per-kernel checklist reflects its accepted
gates. Follow `get_campaign_status` after each kernel. In round mode, use
`request_round_checkpoint` at the assessment boundary if one is not already
pending. Honor a pending checkpoint before advancing. Present a single
numbered Markdown checkpoint with completed task IDs, results, unresolved
items and the decision required. Cite the ChiefPort summary in that document.
Call `acknowledge_checkpoint` after explicit user approval, and reuse the
same numbered report if the decision is pending on resume.

Write a detailed final `report.md` (or `omd-report.md` for an existing
server-owned name) with these sections:

- **What changed and why.** Trace the work from the approved plan to landed
  files and kernels. Explain changes in order, rejected alternatives and
  handoffs that affected the outcome.
- **Measured benefit and cost.** Give the baseline and tested revisions,
  workload, compiler and FP settings, backend, thread counts, timing window,
  sample count and variability where available. Report comparable CPU and
  GPU results, transfer overhead, and observed costs. Identify any declared
  or estimated resource usage separately from measured values.
- **Precision and acceptance.** For every criterion, explain what the fixture
  and comparison establish. Record target, observed absolute/relative/ULP
  measures where relevant, IEEE 754 settings, NaN/Inf and subnormal results,
  affected backend, exact evidence path, and status. Use **Passed**,
  **Failed**, **Unverified**, or **Deferred**. Identify results supplied
  by ChiefPort and locally validated criteria.
- **Follow-up.** Explain what each unresolved issue limits, the next
  comparison or measurement needed, and the criterion it would close.

If the last checkpoint is also the final review, use the final report as
the one user-facing assessment. Export ChiefPort's corresponding report
and cite it as evidence. On resume, re-read the plan, checklist and status,
use `export_port_plan` and `sync_campaign_tasks` for a campaign when
available, and start from the next approved action. If an evidence reset or
a change in the tested inputs invalidates a result, reopen the affected
tasks and cite the replacement evidence when it is available. Update
research and obtain approval for a changed scope or dependency order
before revising the server's approved queue.
