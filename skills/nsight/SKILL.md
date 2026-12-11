---
name: nsight
description: Use when profiling CPU and GPU HPC workloads with NVIDIA Nsight Systems (nsys) and Nsight Compute (ncu), or executing ChiefPort-mcp gated Fortran-to-Modern (Kokkos CPU + GPU) IEEE 754 porting workflows alongside read-only OMD-mcp API documentation.
---

# Nsight Profiling & ChiefPort Porting Workflow

Use NVIDIA Nsight Systems (`nsys`) and Nsight Compute (`ncu`) to collect deterministic performance profiles, and orchestrate **Fortran -> Modern (C++/Kokkos)** ports through **`chiefport-mcp`** and **`omd-mcp`**.

## Strict Role Boundaries (3-Way Split)

Never mix responsibilities across servers:

1. **`nsight` (this skill)**: Runs `nsys` (`--trace=osrt,nvtx` on CPU; `--trace=cuda,nvtx,osrt` on GPU) and `ncu`, exporting machine-readable **`--format json`** or **`--format jsonl`** summary tables (`cuda_gpu_kern_sum:base`, `cuda_gpu_mem_time_sum`, `nvtx_sum`, `osrt_sum`).
2. **`chiefport-mcp` (Workflow Gatekeeper & Porting Memory)**: Holds session/campaign state, enforces the 7-stage evidence gates, statically audits Fortran subroutines, validates IEEE 754 + CPU/GPU portability, and logs/searches all bugs, tips, and interop lessons (`log_finding`, `search_past_findings`).
3. **`omd-mcp` (Read-Only API & Reference Documentation ONLY)**: Queried **only** during the `translation` stage for Kokkos API signatures, headers, and C++ reference docs (`Kokkos::View`, `DualView`, `MDRangePolicy`, `OffsetView`, `Kokkos::isnan`). Never attempt to store workflow state or findings in `omd-mcp`.

## Availability and scope

Standalone profiling does not require MCP servers. Before a gated port, discover ChiefPort tools and schemas. If unavailable or incompatible, report blocked gates; when the user authorizes an ungated port, use the available repository workflow and label the result ungated. Use authoritative Kokkos documentation if OMD documentation is unavailable.

Check `nsys --version`, `nsys stats --help`, and available ChiefPort schemas before relying on examples. Use supported formats and fields; if compatible evidence cannot be accepted, report the gate blocked.

## Session artifacts

For a ChiefPort-gated port, use the `chiefport` skill when installed to
coordinate detailed session research, execution planning, and reporting.
Use this skill for profiler collection and evidence preparation.

For a new workflow, use the ChiefPort `artifact_dir` when the server provides
one. Otherwise run `omd-skills session "short name" --project .` and use the
returned folder under `.omd/sessions/`. Reuse it on resume. Save the Mermaid
plan and ordering rationale to `plan.md`, evidence and alternatives to
`research.md`, and reproducible commands or prerequisites to `quickstart.md`.
Save user-facing summaries as numbered checkpoint Markdown files and a final
`report.md`. When ChiefPort contributes files to a shared folder, reference
its `chiefport-*.md` outputs in the combined review.

## Mandatory ChiefPort Gate Rules

Whenever the user asks to port, modernize, or accelerate a Fortran subroutine or module:

1. **Discover or Initialize First**:
   - Call `chiefport-mcp:list_sessions` (and `list_campaigns` for multi-kernel modules) first so resumed conversations pick up existing work instead of duplicating sessions.
   - If starting fresh, call `init_session` for standalone work. For shared multi-kernel work, collect representative trace evidence and map candidate kernels to source before fixing the queue. In `research.md`, record each ordering decision, evidence, rationale, alternatives, and unresolved prerequisites. Put dependencies ahead of their consumers and use measured impact to prioritize independent kernels.
   - Present the plan derived from research under the project's approval rules. Initialize the campaign with that queue, then initialize its assigned sessions.
   - When supported by the installed schema, pass `queue_rationale`, `kernel_plan`, and `kernel_dependencies` from the approved work plan. Use `export_port_plan` on resume.
2. **Never Edit C++/Fortran Code Early**:
   - Do **not** write or edit ported C++/Kokkos files until `chiefport-mcp` advances the session to `translation` (Stages 1-3—`baseline`, `hotspot`, and `interop_audit`—must pass first).
3. **Prefer Zero-Trust JSON / JSONL Over Self-Reported Numbers**:
   - Export Nsight summaries with `nsys stats --format json` (or `--format jsonl`) and pass those `.json`/`.jsonl` paths to `submit_evidence` so `chiefport-mcp` parses kernel times, shares, and PCIe H2D/D2H copy overhead directly. Use `:base` (e.g., `cuda_gpu_kern_sum:base`) when C++ template mangling obscures Kokkos kernel names.
4. **Enforce CPU + GPU Performance Portability**:
   - Every Kokkos port must compile and run cleanly on **both** CPU Host (`Serial`/`OpenMP`/`Threads`) and GPU Device (`CUDA`/`HIP`/`SYCL`).
   - Never hardcode `Kokkos::Cuda`, `Kokkos::CudaSpace`, or fixed GPU `TeamPolicy` team sizes (`128`, `256`); use `Kokkos::DefaultExecutionSpace`, `Kokkos::AUTO`, and `DualView` / `create_mirror_view_and_copy`.
5. **Enforce Strict IEEE 754 Compliance**:
   - Never pass `-ffast-math`, `-Ofast`, `-fp-model=fast`, `--use_fast_math`, or `--ftz=true` in baseline, correctness, or benchmark builds.
   - Consult `references/ieee754-compiler-flags.md` for exact Host + Device IEEE 754 compiler flags and ULP verification rules.
6. **Respect the 3-Strike Loop Breaker**:
   - If `submit_evidence` or `get_status` returns `"loop_breaker_triggered": true`, **stop retrying blind edits**. Follow `loop_breaker_hint` (`search_past_findings`, isolate on `Serial` CPU, call `reset_stage`, or pause and ask the user).
7. **Document Each Ported Routine in Doxygen**:
   - Every ported subroutine/function carries a Doxygen block in the project dialect (`!>` with `\brief`, `\param[in|out|inout]`, `\return` for CCPP/`!>` Fortran; `/** ... */` with `@brief`, `@param` for C++/Kokkos).
   - Preserve upstream CPU blocks verbatim; add missing fields in the project's existing style and never delete a block.
   - Record device semantics in the block: device residency, assumed shape/stride/contiguity, and team/thread ownership.
   - Missing or stale docs fail the `translation` stage review; fix them before `correctness`.

## 7-Stage Execution Checklist

Consult `references/chiefport-workflow.md` for exact `nsys` CLI invocations and JSON payloads for every stage, and `references/ncu-kernel-roofline.md` when kernel-level roofline/occupancy analysis is needed:

1. **`baseline`**: Instrument target routines with NVTX ranges and verify they appear, then profile unported Fortran on CPU (`nsys profile --trace=osrt,nvtx` -> `nsys stats --report nvtx_sum,osrt_sum --format json`) under IEEE 754 flags (`fp_mode`).
2. **`hotspot`**: Select target subroutine/NVTX range from baseline stats (OS runtime traces alone do not provide subroutine timings) and classify bottleneck (`compute` | `memory` | `latency`).
3. **`interop_audit`**: Run `chiefport-mcp:audit_fortran_subroutine` on the `.f90`/`.F90` source to catch assumed-size `*` arrays, non-1 halo bounds (`OffsetView`), `SAVE`/`COMMON` state, `ieee_arithmetic`, and reductions.
4. **`translation`**: Call `chiefport-mcp:search_past_findings`, query **`omd-mcp`** (read-only) for Kokkos API docs, implement portable CPU+GPU code (`Kokkos::isnan`, `LayoutLeft`, `DualView`) with a complete Doxygen block (see Gate Rule 7), and register shared arrays via `register_portable_view`.
5. **`correctness`**: Build & test under strict IEEE 754 flags across `>=1` Host backend (`Serial`/`OpenMP`) AND `>=1` Device backend (`CUDA`/`HIP`/`SYCL`), comparing `NaN`/`Inf` locations and signs against the reference and checking model-specific Abs/Rel/ULP bounds.
6. **`perf_validation`**: Profile both Kokkos CPU Host and GPU Device under matching inputs, hardware, timing scope, thread counts, and `fp_mode`. Define CPU speedup as Fortran elapsed time divided by Kokkos elapsed time; state the numerator and denominator for transfer overhead. Agree thresholds with the project and report any separate ChiefPort gate requirements. Nsight GPU reports require CUDA; for HIP/SYCL use platform-specific evidence only if ChiefPort accepts it, otherwise mark performance validation blocked.
7. **`complete`**: Log reusable lessons via `chiefport-mcp:log_finding`. For standalone work, use `export_report` for the final summary. For campaigns, check `get_campaign_status` after each kernel and present its `review_report` when `checkpoint_pending` is true. Request the round checkpoint at assessment in round mode if none is pending. Combine the ChiefPort summary with any OMD round assessment. Acknowledge only after explicit user approval. Use full session exports for diagnostics or to assemble a checkpoint summary with older servers.
