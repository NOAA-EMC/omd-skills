# ChiefPort session artifacts and review

## Artifact location

For a new workflow, use the ChiefPort `artifact_dir` when the server provides
one. Otherwise run `omd-skills session "short name" --project .` and use the
returned folder under `.omd/sessions/`. Reuse it on resume. Save the Mermaid
plan and ordering rationale to `plan.md`, evidence and alternatives to
`research.md`, and reproducible commands or prerequisites to `quickstart.md`.
Save user-facing summaries as numbered checkpoint Markdown files and a final
`report.md`. When ChiefPort contributes files to a shared folder, reference
its `chiefport-*.md` outputs in the combined review.

## Session documents

Use the [session templates](session-templates.md) to prepare `spec.md`,
`research.md`, `plan.md`, `quickstart.md`, and `tasks.md`. Begin with the
scope and acceptance criteria. Reuse criterion IDs through planning,
verification and review.

## Research before the campaign plan

Allocate the session folder before selecting kernels. Share an opening workflow
overview with the target queue marked pending. Use
[planning from trace](../orchestrators/nsys/references/planning-from-trace.md)
to collect representative profile evidence and map hot ranges to source.

Complete `research.md` before proposing a kernel queue:

1. Record the active workload, profile window, trace paths, symbol-to-source
   matches, and measurement gaps. Label source-only findings as hypotheses.
2. Classify candidates as translation targets, prerequisites or shared
   utilities, or deferred work. For each target, identify the specific
   producer, consumer, shared layout, or validation dependency that affects
   porting order. A runtime call by itself does not require both routines to
   become targets.
3. Record each ordering decision with **Decision**, **Rationale and evidence**,
   and **Alternatives considered**. Compare hotspot order against dependency
   order. Among independent ready targets, prioritize measured impact and an
   available reference test. Record unresolved questions and the check needed
   to answer each one.
4. End with the recommended queue and a Mermaid dependency diagram. Defer
   targets whose identity, correctness reference, or prerequisite is unresolved.
   Keep approval for any profiling or instrumentation that needs it.

## Campaign plan and review

Derive `plan.md`, `porting_plan.json`, and validation `quickstart.md` from
the research. In the Mermaid diagram, name the kernels or prerequisite files
in execution order. Show parallel branches that join for integration and
verification before dependent work begins. For each step list the objective,
owned files (including tests and build files), prerequisites, and acceptance
checks. Link to research for the rationale.

Only propose parallel work when edit scopes are known and disjoint, neither
task needs another's output, and shared interfaces, generated files and
validation resources have been accounted for. Give workers separate worktrees
and build/output directories. Treat shared build edits and integration as
serial steps, and serialize timing on shared hardware. Keep unknown scopes
serial until research resolves them. Present this plan under the existing OMD
plan approval gate.

Discover installed ChiefPort schemas. After plan approval, pass the approved
queue, checkpoint policy and batch size to `init_campaign`. When available,
pass `artifact_dir`, `queue_rationale`, `kernel_plan`, `kernel_dependencies`
(each target mapped to queued prerequisites), `kernel_files` (edit scopes),
and `parallel_groups` (groups of consecutive independent kernels). Map
supported spec metrics with `acceptance_criteria` when the server provides it.
Read its acceptance evidence section before concluding that an individual
criterion passed.
Keep the selected profile evidence for ChiefPort's baseline and hotspot gates.
Use `export_port_plan` on resume. When new evidence changes the order, update
research first, then revise the plan under the existing approval rules.
Use `revise_port_plan` for changes within the approved kernel set.

## Kernel checklist

The skill owns the detailed `tasks.md`. Allocate the shared folder before
initializing ChiefPort so its generated `chiefport-tasks.md` can coexist
with that execution list. Use the returned `tasks_path` for kernel progress.
ChiefPort maintains one checkbox per kernel in plan order, including serial
steps and parallel groups. Submit final evidence to update kernel progress.
Use the spec target and its accepted measurement to decide whether to close
the linked verification task.
On resume, use `get_campaign_status` for durable progress and
`sync_campaign_tasks` to rebuild a missing or stale checklist. Keep other
OMD work, such as profiling setup or shared build integration, in the round
plan and its progress record.

When the tool schema lacks checklist support or ChiefPort is unavailable,
maintain a local `tasks.md` grouped by the same sequence. Check off a kernel
only after its required correctness and performance evidence is accepted.
Reconcile it with the saved round progress on resume and reopen items if
verification is reset.

After each completed session, inspect `get_campaign_status`. While
`checkpoint_pending` is false, continue approved work and keep full
`export_report` output for diagnostics on demand. When pending, present
`review_report` once and wait for explicit user approval before calling
`acknowledge_checkpoint`. In round mode, call `request_round_checkpoint` at
assessment unless a checkpoint is already pending. Combine the ChiefPort
report with the OMD assessment in one review, adding GPU-active percentage,
timeline whitespace, workload wall-time change, and next-round candidates.
At campaign completion, use the final campaign report for that review. With
older ChiefPort versions, build the same summary from session exports at the
review boundary. Use existing assigned sessions on resume.
