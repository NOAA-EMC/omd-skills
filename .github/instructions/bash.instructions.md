---
description: NWS Office of Modeling and Development - Bash Guidelines (Google Style & EE2)
applyTo: "**/*.{sh,bash}"
---

# Bash Guidelines: Google Style Guide & NCO EE2 Compliance

Follow project shell compatibility and style. Use the [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html) for Bash where it fits. Sections 2 and 3 apply to WCOSS and NCO operational delivery. See the [EE2 review gate](ee2-review-gate.instructions.md) for target scope.

---

## 1. Google Shell Style Guide Foundations
* **Interpreter Shebang:** Use a shebang for the intended interpreter and deployment. For WCOSS J-jobs, use an interpreter permitted by the current EE2 standards.
* **The Main Function:** For substantial Bash executables, put orchestration in a `main` function and invoke it with `main "$@"` after the function declarations.
* **Function Declarations:** Declare functions using `my_func() { ... }`. Never use the legacy `function` keyword.
* **Local Variables:** Always declare variables inside functions using `local` (e.g., `local var_name="value"`). Keep variables local to restrict scope clutter.
* **Variable Expansion:** Always quote variable expansions to prevent word splitting and globbing issues. Prefer `"${var}"` over `$var`.
* **Tests and Evaluations:** Use `[[ ... ]]` in Bash when appropriate. Use POSIX test syntax in portable scripts.
* **Command Substitution:** Always use `$(command)` for command substitution. Never use legacy backticks (\`command\`).

---

## 2. EE2 Operational Scripting Architecture (The J-Job Layer)
For NCO operational workflows, use J-jobs, ex-scripts, and ush-scripts as defined in the EE2 standards. Export the job environment through the layers using the documented interfaces.

* **J-Jobs (`jobs/` directory):**
  * Naming: Must adhere to `JAAAAA` (Capital `J` followed by all caps, no file extension).
  * Purpose: Sets operational paths (`$DATA`, `$COMIN`, `$COMOUT`, `$EXECmodel`, `$USHmodel`) and temporal limits (`$PDY`, `$cycle`), clears/initializes the work area, and invokes the matching ex-script.
  * Constraint: Never alter or overwrite variables established at the J-Job level further downstream.
* **Ex-Scripts (`scripts/` directory):** The core driver logic for a specific application task. Called cleanly by the J-Job wrapper.
* **Ush-Scripts (`ush/` directory):** Utility scripts called by ex-scripts to execute modular, repetitive workflows.

---

## 3. Strict EE2 Environment & Safety Constraints
* **Path Sanitation:** Do not append or prepend the current directory (`.`), `$USHmodel`, or `$EXECmodel` to the system `$PATH`. Invoke scripts and executables explicitly via their fully qualified environment pathing (e.g., `$USHmodel/my_utility.sh` or `$EXECmodel/forecast_kernel`).
* **Environment Sourcing:** Rely on the `prod_util` module to cleanly populate the environment instead of hardcoding absolute configuration targets.
* **No Background Processes:** Never use the ampersand `&` to run processes or utilities in the background. Use the approved scheduler and launcher for all work in the operational allocation.
* **Output Destinations:** Strictly direct script outputs to `$DATA`, `com`, or `nwges`. Never allow scratch, logging, or debugging streams to write to user home directories or work footprints.

---

## 4. Error Logging & Exception Handling
* **Check failures:** Check and propagate failures from critical commands and pipelines. Use Bash strict options where appropriate and account for exceptions to `errexit`. Use NCO error utilities where the operational interface requires them.
* **Operational Message Prefixes:**
  * For NCO operational delivery, print fatal execution errors starting exactly with `FATAL ERROR:`.
  * For NCO operational delivery, print recovery warnings starting exactly with `WARNING:`.
  * Use the prescribed NCO trace format for operational logs.
* **Zero False Errors:** Guard commands to eliminate accidental log clutter. Check for file presence (`if [[ -f "${FILE}" ]]; then`) before attempting manipulation commands (`cat`, `rm`, `mv`) so operational scraping utilities do not flag false-alarm system alerts.
* **Operational Logging:** When the job contract requires separate streams, write them to the approved destinations. For example:
```bash
  "$EXECmodel/forecast_core" >> "$pgmout" 2> "$DATA/errfile"
```
