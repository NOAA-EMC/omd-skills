---
description: NCO EE2 review gate and portability routing (portable vs WCOSS rules)
applyTo: "**/*"
---

# NCO EE2 Review Gate & Portability Routing

*Source: [ee2-standards skill](../../skills/omd-standards/ee2-standards/SKILL.md), vendored from ee-docs 11.0.0.*

## Portability Routing

- **Target is WCOSS or an NCO operational delivery:** apply the full [EE2 standards](ee2-standards.instructions.md) and both sets of checks below.
- **Target is RDHPCS, a workstation, or research-only:**
  - Use the **[portable]** checks where they apply to the project.
  - Do NOT present research-environment advice as full EE2 compliance.
  - Do NOT block a research script for a missing `$SENDDBN`, `prep_step`, `dbn_alert`, `JAAAAA` J-job naming, or PBS directive.

### Rule Tags

- **[portable]**: General review checks such as cleanup, dead-code removal, and descriptive errors. Apply exact message prefixes, output formats, headers, and filenames when the project requires them.
- **[WCOSS]**: PBS, ecFlow, and COM mechanics (`$COMOUT`, `prep_step`, `dbn_alert`, `FORTn` units, J-Job naming).

---

## 20-Item EE2 Review Gate

Triage list of the highest-severity EE2 violations:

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
