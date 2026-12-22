---
name: ee2-standards
description: >
  NCO HPC Environment Equivalence (EE2) production standards for code, shell scripts,
  and job delivery on WCOSS. Use when writing or reviewing operational Fortran, C,
  Python, or Bash for NCO delivery, checking FATAL ERROR and WARNING conventions,
  restart and cleanup rules, COM directory and file naming, prod_util calls such as
  err_chk or prep_step, module-driven builds, or release and bugfix branch naming.
metadata:
  version: "1.0"
  domain: standards
  source: https://nws-hpc-standards.readthedocs.io/en/stable/
  upstream_version: "ee-docs 11.0.0"
  as_of: "2026-11-02"
compatibility: >
  Reference and review skill; no cluster access required. Rules tagged WCOSS apply to
  NCO operational delivery. Use portable principles where they fit RDHPCS and research work.
allowed-tools: Read Grep Glob
---

# EE2 Standards

NCO HPC Environment Equivalence (EE2) production standards, vendored from ee-docs 11.0.0.
Use this skill to author or review code, shell scripts, job cards, and delivery branches
that will run in, or be handed to, the NCO operational suite.

## Which reference to load

| Task | Reference |
|---|---|
| The ecFlow → job card → J-job → ex-script → ush chain | `references/workflow.md` |
| Standard environment variables (`$COMROOT`, `$DATA`, `SENDDBN`, …) | `references/environment-variables.md` |
| Output file naming | `references/file-naming.md` |
| `prod_util` calls (`prep_step`, `err_chk`, `cpreq`, …) | `references/production-utilities.md` |
| Date and GRIB utilities (`finddate.sh`, `ndate`, `setpdy.sh`, `wgrib2`) | `references/date-and-grib-utilities.md` |
| Error handling, restart, cleanup, compiled and interpreted code rules | `references/standards.md` |
| DBNet dissemination | `references/dataflow.md` |
| Branch and tag naming, package vertical structure | `references/code-delivery.md` |
| Worked job card, J-job, ex-script, and makefile examples | `references/examples.md` |

## Portability routing

- **WCOSS or NCO operational delivery:** Apply the full EE2 requirements that are relevant to the workload. Use the documented exceptions and the current NWS standards.
- **RDHPCS, workstation, or research-only work:** Use portable principles where they fit the project and follow local site and project requirements. Reserve NCO delivery requirements for an operational target.
- **Unknown target:** State the assumption or clarify the target when it would change the advice.

**Portable principles** include reporting meaningful errors, propagating failures, managing scratch and durable outputs, and keeping paths configurable. **Operational requirements** include exact message prefixes, the 15-minute restart rule and its exemptions, production shell process rules, ASCII and DOCBLOCK requirements, COM paths, and NCO job and delivery conventions.

## Review gate

Use this checklist with the referenced requirements. **[portable]** means general review guidance. **[WCOSS]** means a requirement for the applicable NCO operational delivery.

1. **Silent failure** [portable] — check and propagate failures from critical commands. Use `err_chk` when required for NCO delivery. (`standards.md`, `production-utilities.md`)
2. **Wrong message prefix** [WCOSS] — fatal errors do not start with `FATAL ERROR:`; warnings not with `WARNING:`. (`standards.md`)
3. **Vague error** [portable] — "Missing GFS data" instead of naming the specific missing file and directory. (`standards.md`)
4. **No restart on a long job** [WCOSS] — an NCO production job over 15 minutes lacks restart capability and has no documented exemption. (`standards.md`)
5. **Background processing** [WCOSS] — a production job backgrounds work outside the approved launcher. (`standards.md`)
6. **Working directory not cleaned up** [portable] — not removed on success, or durable output not staged to the intended destination. (`standards.md`)
7. **External symlink** [portable] — a symlink points outside the package. (`standards.md`)
8. **Non-ASCII output** [WCOSS] — carriage returns or stylized quotes in files or stdout. (`standards.md`)
9. **No DOCBLOCK** [WCOSS] — a source file or script lacks a documentation header. (`standards.md`)
10. **Dead code** [portable] — commented-out executable statements left in. (`standards.md`)
11. **Suppressed warnings** [portable] — compiler warnings silenced or the `-W` level lowered. (`standards.md`)
12. **Unwrapped `dbn_alert`** [WCOSS] — not guarded by a `$SENDDBN`/`$SENDDBN_NTC` check. (`dataflow.md`)
13. **Missing `prep_step`** [WCOSS] — no `prep_step` before an executable using `FORTn` units. (`production-utilities.md`)
14. **Absolute paths** [portable] — hardcoded paths to executables, libraries, or products in source, makefiles, or scripts. (`standards.md`)
15. **Hidden modules** [WCOSS] — a build uses a hidden module or a library not in `module avail`. (`standards.md`)
16. **`$job`/`$envir`/`$model_ver` in file names** [WCOSS] — output names not stable across environments. (`file-naming.md`)
17. **Inline date math** [WCOSS] — date arithmetic not using `finddate.sh`, `ndate`, or `setpdy.sh`. (`date-and-grib-utilities.md`)
18. **No shebang or indirect invoke** [portable] — a script lacks `#!`, or is run as `sh script` instead of directly. (`standards.md`)
19. **Dev work areas present** [WCOSS] — benchmarking tools or developer paths remain before IDSB submission. (`standards.md`)
20. **Wrong delivery branch or tag name** [WCOSS] — not `release/vX.Y`, `bugfix/…`, `hotfix/…`, or `vX.Y-rc<#>` starting at 0. (`code-delivery.md`)

## Scope

This skill covers the NCO EE2 standards document only. It does not cover MPI
deadlock-prevention, data layout, federal security or PII handling, or determinism and
NaN guidance — that material is separate OMD content, not EE2.
