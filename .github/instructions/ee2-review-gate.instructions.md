---
description: NCO EE2 review gate and portability routing (portable vs WCOSS rules)
applyTo: "**/*"
---

# NCO EE2 Review Gate & Portability Routing

Use the [ee2-standards skill](https://github.com/NOAA-EMC/omd-skills/tree/develop/skills/omd-standards/ee2-standards) for the detailed review checklist and references.

## Applicability

- **WCOSS or NCO operational delivery:** Apply the full EE2 requirements that are relevant to the workload. Use the documented exceptions and the current NWS standards.
- **RDHPCS, workstation, or research-only work:** Use portable principles where they fit the project and follow local site and project requirements. Reserve NCO delivery requirements for an operational target.
- **Unknown target:** State the assumption or clarify the target when it would change the advice.

**Portable principles** include reporting meaningful errors, propagating failures, managing scratch and durable outputs, and keeping paths configurable. **Operational requirements** include exact message prefixes, the 15-minute restart rule and its exemptions, production shell process rules, ASCII and DOCBLOCK requirements, COM paths, and NCO job and delivery conventions.

## Review

For operational delivery, check error handling, restart and cleanup, execution and dataflow, file naming, and the delivery package against the applicable references. On other targets, review failure handling and portability using project and site rules. Missing NCO utilities, J-job names, or COM paths do not block research work.

Performance advice is reviewed against the project's scientific baseline and supported host, MPI, or accelerator configurations. A successful performance check does not establish EE2 compliance.
