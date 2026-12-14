# Parallel kernel porting

The lead agent can delegate Phase 4 when the user opts in and the client
supports subagents and isolated Git worktrees. Record the opt-in and the
proposed independent groups in the existing porting plan's
`overall_comment` and show them at plan review. An explicit request to use
kernel subagents counts as opt-in. An existing approved plan without opt-in,
an unavailable tool, or an empty set of independent targets uses the ordinary
serial workflow. Record any fallback in the next progress update.

## Choose the work

1. Use the approved `functions[]` in plan order. Finish required refactors
   and device utilities before dispatching their dependents. If a target
   depends on another target, integrate and verify that dependency first.
   Check the actual call sites, build edits, bindings, layouts, shared
   buffers and residency or synchronization changes. Only group targets
   whose worker edits and runtime dependencies are independent. When in
   doubt, port in dependency order. The lead owns shared edits and applies
   any common prerequisites before the group starts.
2. Check for a pending review and reconcile outstanding assignments before
   dispatching. Use a maximum of two concurrent workers for the initial
   rollout. Under a kernel checkpoint run at most one target before review.
   Under a batch checkpoint, compute remaining slots as the batch size
   minus the verified completions since review and all outstanding
   accepted or dispatched assignments awaiting verified completion. Use
   ChiefPort's pending flag and unreviewed completion count for an active
   ChiefPort campaign. Round and campaign modes can fill both slots within
   already approved scope. A worker result does not free a checkpoint slot:
   the lead must integrate and record completion or explicitly retire the
   assignment without advancing it.
3. Give each worker one kernel, its approved plan entry and flavor references,
   original-language baseline, specific file ownership, and a separate Git
   worktree at the same verified base. Use separate build and artifact
   directories. Keep a dispatch record in the round's artifacts with each
   kernel's base SHA, worktree, session ID when applicable and status. On
   resume, reconcile it with the actual worktrees and checkpoint state before
   retrying. The lead creates or resumes one canonical ChiefPort session
   per kernel for a linked ChiefPort campaign.

## Worker handoff

Workers translate the assigned kernel and run its standalone checks against
the original implementation using the applicable flavor and transition
guides. Try Serial and host OpenMP where supported and record each outcome.
If the required GPU or toolchain is unavailable, report GPU verification
as pending. Preserve the cross-language Stage A correctness requirement.

Return the patch or worktree commit, base SHA, touched files, exact commands,
evidence paths, backend results, blockers and reusable findings. Leave
shared edits, campaign evidence submissions, completion bookkeeping, and
user approvals to the lead. If a worker discovers an overlapping edit, new
dependency or deviation, return the blocker with the worktree preserved.
GPU runs require a device assignment from the lead. Never overlap
performance profiling on the same GPU.

## Integrate and review

The lead inspects each handoff, checks scope and conflicts, and integrates
accepted patches in approved dependency order. Run the required standalone
and combined checks on the integrated tree. Record fresh evidence in the OMD
session. For a linked ChiefPort campaign, also submit it from the campaign's
canonical project path.
Keep worker artifacts as supporting records. If integration or verification
fails, keep the kernel in progress and use the existing retry and blocker
rules. Record reusable findings with their source and applicable backend.
Only count a kernel toward a review boundary when its required checks have
passed and its completion is recorded through the existing workflow.

The lead handles all review prompts. At a pending checkpoint, stop dispatch
and advancement until the user approves. After approval, continue the
approved queue without asking for a separate approval for a worker handoff.
