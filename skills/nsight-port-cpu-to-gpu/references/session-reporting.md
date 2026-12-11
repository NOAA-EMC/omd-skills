# OMD port session artifacts and review

## Artifact location

The skill runs the complete workflow with project tools and local evidence.
ChiefPort is optional. Start a session before selecting targets and store the
project-relative artifact path as `session_artifact_dir` in the existing
`.nsight-ai-port/progress.json`. Reuse the saved folder on resume. If an
older in-progress run has no saved path, allocate one and link any existing
evidence. The bundled helper needs only Python 3.8+ and works from a copied
or symlinked skill:

```sh
python3 /path/to/installed/nsight-port-cpu-to-gpu/scripts/session_artifacts.py "short name" --project .
```

If installed, `omd-skills session "short name" --project .` calls the same
helper. Save workflow documents under the printed `.omd/sessions/` path.
Keep raw profiles, benchmark results, and correctness logs in the existing
artifact layout. Cite their exact paths and scopes from the review.

## Session documents

Use the [session templates](session-templates.md) to prepare `spec.md`,
`research.md`, `plan.md`, `quickstart.md`, and `tasks.md`. Begin with the
scope and acceptance criteria. Reuse criterion IDs through planning,
verification and review.

## Research before the campaign plan

Allocate the session folder before selecting kernels. In `plan.md`, record and
share the opening workflow, including the profile window to capture, how the
skill will map dependencies, and the planned approval and verification points.
Mark the target queue pending until research supports it. Use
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
plan approval gate. Once approved, turn the steps into `tasks.md` checkboxes
with stable IDs, prerequisites, and criterion IDs before starting edits.

## Optional ChiefPort integration

If the user requests a linked ChiefPort campaign or the selected workflow
requires one, discover its installed schemas. After plan approval, pass the
approved queue, checkpoint policy and batch size to `init_campaign`. When available,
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

## Execution and review with local evidence

Use the skill's `porting_plan.json` and `progress.json` to choose and track
approved work. Use the detailed `tasks.md` for action-level progress. Close
an edit task when the edit and its listed checks are done. Close a criterion
task only when its actual project test or benchmark meets the spec target.
Persist criterion results in `progress.json` under `acceptance_results`, keyed
by spec ID. Record the tested revision, workload and configuration, observed
value and unit, threshold, status, and evidence path. Use **Failed** for observed misses,
**Unverified** when evidence is absent or incomparable, and **Deferred** when
the work is explicitly postponed. Reopen dependent tasks and invalidate stale
results if source or test scope changes.

Use the locally persisted `checkpoint_pending` and existing checkpoint policy.
At each due review, write a single numbered `checkpoint-NNN.md` from the
recorded results and this round's task changes. Retain the same filename when
resuming a pending review. For final review, write `report.md` covering every
criterion. If the final review is also the last checkpoint, use one report.
Follow the existing approval rules. A task or criterion result never counts
as user approval.

## Reconcile ChiefPort evidence when connected

Use the same session folder and detailed `tasks.md`. ChiefPort's separate
`chiefport-tasks.md` and accepted evidence can corroborate local results.
Use `get_campaign_status` and `sync_campaign_tasks` to reconcile those
kernel statuses after resuming. Record each linked criterion result in the
local acceptance record. A ChiefPort gate pass and the project's stricter
criterion can have different outcomes.

For linked campaigns, check ChiefPort's pending status after each completed
session and honor pending approval across both systems. In round mode, call
`request_round_checkpoint` at assessment if one is not already pending.
Combine the ChiefPort report and the OMD assessment in one review, citing
`chiefport-*.md` within the OMD report. Acknowledge each pending checkpoint
only after explicit user approval. Keep full session exports available for
diagnostics.
