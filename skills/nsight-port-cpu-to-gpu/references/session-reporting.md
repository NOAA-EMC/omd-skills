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

## Campaign plan and review

For a ChiefPort campaign, discover the installed tool schemas first. Pass the
checkpoint policy and batch size at creation, and assign each session its
queued `kernel_name`. Share an opening Mermaid workflow and explain why the
baseline, audit, correctness, and performance gates run in that order. If
targets still need trace evidence, label the queue as pending and finish the
Phase 1 plan before assigning kernels. Keep `porting_plan.json` as the round
plan and follow its existing approval gate.

When supported, pass `queue_rationale` and `kernel_plan` to `init_campaign`
using the selected targets and their evidence requirements. Pass an existing session folder as `artifact_dir` when supported. Present its
`port_plan` (including the Mermaid diagram) in the same plan review. On resume,
retrieve it with `export_port_plan`. Use `revise_port_plan` if trace evidence
changes the order or notes for the same approved kernel set. Changes in scope
still require the normal OMD Skills plan approval.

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
