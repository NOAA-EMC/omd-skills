---
description: NOAA RDHPCS and HPC workload manager guidelines (Slurm, PBS, fleet policies)
applyTo: "**/*.{sh,bash}"
---

# HPC job scripts

For batch jobs, use `slurm` or `pbs` and the skill for the target RDHPCS system. Match launcher ranks and threads to requested resources and return the launcher status. Check the [site documentation](https://docs.rdhpcs.noaa.gov/) for modules, queues, scratch, and HPSS. For NCO delivery, also use `ee2-standards`.
