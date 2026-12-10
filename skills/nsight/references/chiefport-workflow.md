# ChiefPort + Nsight JSON/JSONL Command & Payload Reference

Commands and payloads are illustrative. Check `nsys --version`, `nsys stats --help`, and installed ChiefPort schemas for supported formats, reports, output paths, and fields. Verify generated files before submission. No specific versions are verified by this guide; mark the gate blocked if compatible evidence cannot be produced or accepted.

## Optional Campaign Setup (Multi-Subroutine Modules)

When porting multiple Fortran subroutines that share arrays:

1. Call `chiefport-mcp:list_campaigns(project_path="/path/to/project")` to check for an active campaign.
2. Or initialize one:
   ```json
   {
     "campaign_id": "ufs-microphysics-01",
     "project_path": "/path/to/project",
     "kernel_queue": ["advect_3d_", "sedimentation_", "saturation_adj_"],
     "target": "kokkos"
   }
   ```
3. Initialize or resume one session per kernel using the campaign ID and the
   exact queued `kernel_name`. With kernel subagents, the lead owns these
   sessions and submits evidence verified in the campaign project checkout.
   Workers return patches and standalone results from isolated worktrees.
   See [parallel kernel porting](../../nsight-port-cpu-to-gpu/references/kernel-subagents.md).

---

## Stage 1: `baseline` (Fortran CPU Profile)

Instrument the target Fortran routines with named NVTX ranges, rebuild, and confirm the ranges appear in the report before selecting a hotspot. OS runtime tracing alone does not measure subroutine time. If NVTX instrumentation is unavailable, use a supported CPU sampling report to identify candidates and obtain the baseline evidence required by ChiefPort before proceeding. Profile the original binary and export JSON stats:

```bash
nsys profile --trace=osrt,nvtx --sample=cpu --force-overwrite=true -o reports/fortran_base ./build_fortran/model_exe
nsys stats --report nvtx_sum,osrt_sum --format json --output reports/fortran_base reports/fortran_base.nsys-rep
```

Submit evidence to `chiefport-mcp:submit_evidence`:

```json
{
  "report_path": "reports/fortran_base_nvtx_sum.json",
  "fp_mode": "ieee754_strict",
  "compiler_flags_fortran": "-O2 -fno-fast-math -ffp-contract=off",
  "cpu_threads": 16
}
```

---

## Stage 2: `hotspot`

```json
{
  "kernel_name": "advect_3d_",
  "bottleneck": "memory"
}
```
Confirm the installed server response indicates how hotspot percentages are extracted and validated.

---

## Stage 3: `interop_audit`

First run the read-only Fortran static scanner:
- `chiefport-mcp:audit_fortran_subroutine(session_id, fortran_file="src/advect.F90", subroutine_name="advect_3d")`

Then submit audit evidence:

```json
{
  "fortran_file": "src/advect.F90",
  "subroutine_name": "advect_3d",
  "indexing_strategy": "Kokkos::Experimental::OffsetView preserving (-2:nx+3) halo indices",
  "blocker_mitigation": "Moved SAVE counter into explicit state struct"
}
```

---

## Stage 4: `translation` (ChiefPort Findings + Read-Only `OMD-mcp`)

1. `chiefport-mcp:search_past_findings(query="LayoutLeft OffsetView DualView")`
2. Query `omd-mcp` **strictly for read-only Kokkos API signatures and headers**.
3. If part of a campaign, register persistent buffers via `chiefport-mcp:register_portable_view`.
4. Submit translation evidence:

```json
{
  "modified_files": ["src/advect_kokkos.cpp", "src/advect_interop.F90"],
  "kokkos_constructs": [
    "Kokkos::DefaultExecutionSpace",
    "Kokkos::Experimental::OffsetView",
    "Kokkos::MDRangePolicy",
    "Kokkos::isnan"
  ],
  "uses_iso_c_binding": true,
  "layout_strategy": "LayoutLeft preserves Fortran column-major unit stride for CPU SIMD and warp coalescing on GPU"
}
```

---

## Stage 5: `correctness` (Strict IEEE 754 on CPU Host + GPU Device)

These values are examples, not evidence. Derive tolerances from model requirements and reference tests. Compare NaN/Inf locations and signs against the reference, including intentional masks; populate fields only from actual results and supported schemas.

```json
{
  "build_passed": true,
  "ieee754_compliance": {
    "ieee_strict_mode": true,
    "compiler_flags_host": "-O2 -fno-fast-math -ffp-contract=off -fno-unsafe-math-optimizations",
    "compiler_flags_device": "-O2 --fmad=false --prec-div=true --prec-sqrt=true --ftz=false",
    "nan_inf_checked": true,
    "subnormals_preserved": true,
    "has_parallel_reductions": true
  },
  "backends_tested": ["Serial", "OpenMP", "CUDA"],
  "test_log_path": "reports/ctest_ieee754.log",
  "fields": [
    {
      "name": "q_tracer",
      "max_abs_error": 0.0,
      "abs_tolerance": 1.0e-15,
      "max_ulp_error": 0,
      "rms_error": 0.0
    },
    {
      "name": "mass_sum",
      "max_abs_error": 1.5e-12,
      "abs_tolerance": 1.0e-11,
      "max_rel_error": 2.0e-14,
      "rel_tolerance": 1.0e-12,
      "max_ulp_error": 18,
      "rms_error": 1.5e-12
    }
  ]
}
```

---

## Stage 6: `perf_validation` (Dual-Target CPU + GPU JSON & PCIe Check)

This Nsight evidence workflow supports NVIDIA CUDA devices. For HIP or SYCL, use the platform profiler and proceed only if ChiefPort accepts equivalent evidence; otherwise report the validation as blocked rather than claim a pass. Profile **Kokkos CPU Host** (`OpenMP`) and **Kokkos GPU Device** (`CUDA`):

```bash
# 1. Kokkos CPU Host profile
nsys profile --trace=osrt,nvtx --sample=cpu --force-overwrite=true -o reports/kokkos_cpu ./build_omp/model_exe
nsys stats --report nvtx_sum --format json --output reports/kokkos_cpu reports/kokkos_cpu.nsys-rep

# 2. Kokkos GPU Device kernel (:base strips C++ template bloat) + memcpy profile
nsys profile --trace=cuda,nvtx,osrt --force-overwrite=true -o reports/kokkos_gpu ./build_cuda/model_exe
nsys stats --report cuda_gpu_kern_sum:base --report cuda_gpu_mem_time_sum --format json --output reports/kokkos_gpu reports/kokkos_gpu.nsys-rep
```

Define timing scope and acceptance thresholds with the project. CPU speedup is Fortran elapsed time divided by Kokkos elapsed time for matching workloads; state the numerator and denominator for transfer overhead. Report any server-enforced gate separately. Submit measured evidence using supported fields:

```json
{
  "fp_mode": "ieee754_strict",
  "compiler_flags_perf": "-O3 -fno-fast-math -ffp-contract=off",
  "cpu_report_path": "reports/kokkos_cpu_nvtx_sum.json",
  "cpu_backend": "OpenMP",
  "gpu_report_path": "reports/kokkos_gpu_cuda_gpu_kern_sum_base.json",
  "gpu_kern_jsonl_path": "reports/kokkos_gpu_cuda_gpu_kern_sum_base.json",
  "gpu_mem_jsonl_path": "reports/kokkos_gpu_cuda_gpu_mem_time_sum.json",
  "gpu_backend": "CUDA"
}
```

## Shared findings across kernels

When ChiefPort is available, before starting each kernel use `chiefport-mcp:search_past_findings` for
relevant compiler, backend, portability or numerical issues. Results span
sessions and projects in the configured ChiefPort root. Check source session,
project, kernel and context where known; missing legacy provenance is unknown.
Apply a finding only when relevant, and retain all evidence and approval gates.
Per-session finding views are recoverable from saved session records.
If ChiefPort is unavailable, report that the shared search was not performed;
continue unless the user explicitly requires it.
