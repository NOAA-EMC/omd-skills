---
description: Environment routing for local, cloud, and HPC work
applyTo: "**/*"
---

# Environment and HPC routing

When a build, test, benchmark, storage choice, or batch job depends on the environment, identify both the current execution environment and the intended workload target. Use the user's target and project configuration first. When needed, check the hostname, tool availability, or scheduler evidence to distinguish a workstation, cloud runner, HPC login node, and compute allocation. Apply the target's site rules and run checks only where supported. If uncertainty changes the advice, state the assumption or ask. Skip detection for environment-independent work.

For batch jobs, use `slurm` or `pbs` and the skill for the target RDHPCS system. Match launcher ranks and threads to requested resources and return the launcher status. Check the [site documentation](https://docs.rdhpcs.noaa.gov/) for modules, queues, scratch, and HPSS. For NCO delivery, also use `ee2-standards`.
