---
name: chiefport
description: Use when planning, executing, resuming, or reviewing a ChiefPort MCP-gated Fortran-to-C++/Kokkos port with strict IEEE 754, CPU and GPU validation, and detailed OMD session reports.
---

# ChiefPort porting

Use this skill for a ChiefPort-gated port of one Fortran routine or a campaign
of dependent routines. Use the project's profiler and reference workloads.
Use the `nsight` skill for NVIDIA profiling when it is installed.

## Discover and open the session

1. Discover the installed ChiefPort tools and schemas. Call `list_campaigns`
   and `list_sessions` with the canonical project path. Select the matching
   campaign or standalone session by project, target and kernel. Read its
   status before allocating a folder or submitting evidence.
2. Reuse the returned `artifact_dir` on resume. For new work, allocate one
   numbered `.omd/sessions/NNN-short-name/` folder before profiling. Run
   `omd-skills session "short name" --project .` when available. A copied
   skill can create the four opening documents directly using the [session
   guide](references/session-documents.md).
3. Write `spec.md` and the opening `plan.md`. Collect research, derive the
   actual execution order, and present the detailed plan for approval.
   If ChiefPort or required profiling is unavailable, record the blocked
   stage and continue any research the project can do. Keep the gated
   execution pending.

The skill writes the opening and detailed documents. ChiefPort holds the gate
state and publishes its accepted-evidence summaries in the shared folder.
Use [session documents](references/session-documents.md) for the structure,
tool calls, resume behavior and review boundaries.

## Execute the approved plan

For one routine, attach the existing folder to `init_session`. For a
campaign, attach it to `init_campaign` and use the exact queued kernel
name when starting each assigned session. Read the returned stage.
Review `artifact_warning` if present and preserve the original OMD folder.
Use `get_status` and `get_campaign_status` for the next permitted action.

1. **Baseline.** Build and profile the original workload under strict IEEE 754.
   Submit the profiler artifact, actual mode and build settings.
2. **Hotspot.** Confirm the routine's identity and measured scope in the
   profile. Identify what limits it using the available evidence.
3. **Interop audit.** Audit the target Fortran with
   `audit_fortran_subroutine`. Submit the verified source path, indexing plan
   and mitigations for shared state, storage layout, halos or reductions.
4. **Translation.** Start port edits after ChiefPort advances to this stage
   and the approved plan allows the work. Search relevant findings with
   `search_past_findings`. Preserve the documented interface, portability
   and data layout. Record edited files and backend constructs. Use
   read-only API documentation for signatures.
5. **Correctness.** Build and test at least one supported CPU backend and
   one supported GPU backend. Capture the actual strict flags, compare
   NaN/Inf behavior and subnormal handling, and measure project-specific
   absolute, relative and ULP limits against the reference. Disable fast
   math and unsafe floating-point transformations on baseline and port.
6. **Performance.** Submit comparative profiler artifacts for CPU and GPU
   using matched inputs and timing scope. Record backend, compiler flags,
   thread counts, warmups and sample counts. Document transfer costs and
   missing device evidence. A CPU-only result leaves the device gate open.
7. **Complete.** Log reusable findings with provenance. Use `export_report`
   for a standalone session or `export_campaign_report` for the final
   campaign. Write the final assessment in the session folder.

Use `submit_evidence` with evidence matching the current gate and installed
schema. Respect rejections and loop-breaker hints, and address the cause
before retrying. Keep the detailed task list and final report aligned with
accepted evidence, explicit approvals and the project-specific criteria.
