---
description: NCO HPC Environment Equivalence (EE2) Standards
applyTo: "**/*"
---

# NOAA NWS Office of Modeling and Development - EE2 Standards

Use the [ee2-standards skill](https://github.com/NOAA-EMC/omd-skills/tree/develop/skills/omd-standards/ee2-standards) for the detailed requirements, examples, and review checklist. The [NWS HPC Standards](https://nws-hpc-standards.readthedocs.io/en/stable/) are authoritative for NCO delivery.

## Applicability

- **WCOSS or NCO operational delivery:** Apply the full EE2 requirements that are relevant to the workload. Use the documented exceptions and the current NWS standards.
- **RDHPCS, workstation, or research-only work:** Use portable principles where they fit the project and follow local site and project requirements. Reserve NCO delivery requirements for an operational target.
- **Unknown target:** State the assumption or clarify the target when it would change the advice.

**Portable principles** include reporting meaningful errors, propagating failures, managing scratch and durable outputs, and keeping paths configurable. **Operational requirements** include exact message prefixes, the 15-minute restart rule and its exemptions, production shell process rules, ASCII and DOCBLOCK requirements, COM paths, and NCO job and delivery conventions.

## Operational checks

- Report fatal errors with `FATAL ERROR:` and warnings with `WARNING:`. Report missing required inputs, backup data use, and omitted data of opportunity as specified by the standards.
- Use the documented ecFlow, PBS, J-job, ex-script, and ush workflow and its environment and output paths. Follow the job's required `prod_util` and dissemination rules.
- Validate restart and cold-start behavior where required. For NCO production jobs over 15 minutes, follow the restart requirement and its data-assimilation exemption.
- Use approved compiler and library modules, file naming, ASCII output, and documentation for delivery. Verify these details through the skill for the target workload.
