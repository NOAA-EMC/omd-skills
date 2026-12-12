---
description: NOAA RDHPCS and HPC workload manager guidelines (Slurm, PBS, fleet policies)
applyTo: "**/*.{sh,bash}"
---

# NOAA RDHPCS & HPC Workload Manager Guidelines

*Sources: [Slurm skill](../../skills/hpc-skills/slurm/SKILL.md), [PBS skill](../../skills/hpc-skills/pbs/SKILL.md), and [NOAA RDHPCS documentation](https://docs.rdhpcs.noaa.gov/). Check the target system's current policies before using its queues, paths, or modules.*

## 1. Slurm & PBS Batch Script Standards

- **Directive Consistency**:
  - Slurm: match launcher ranks to `--ntasks` and thread count to `--cpus-per-task`. Read `SLURM_CPUS_PER_TASK` when the job requests it explicitly.
  - PBS: derive rank and thread counts from the requested `select` resources (`ncpus`, `mpiprocs`, and `ompthreads`) and site launcher guidance. Set `OMP_NUM_THREADS` to the requested thread count when needed.
- **Environment & Module Discipline**:
  - Load modules in the batch environment using the site's documented setup. Purge inherited modules only when that setup permits it.
  - Pin explicit compiler and library module versions rather than loading default/floating modules.
  - Rely on scheduler environment variables (`$SLURM_JOB_ID`, `$SLURM_SUBMIT_DIR`, `$PBS_JOBID`) rather than hardcoded paths.
- **Exit Status Propagation**:
  - Propagate the launcher exit status. If the script runs cleanup afterward, save the status before cleanup (including in strict mode) and return it to the scheduler.

---

## 2. NOAA RDHPCS Shared Fleet Policies

Check site-specific access, storage, and transfer rules for the target system.

- **Login Nodes are Non-Compute**:
  - Shared login/front-end nodes are for editing, job submission, and minor transfers only.
  - Use the site's designated build or compute resources for intensive work. Follow site policy for compilation and transfers.
- **Never Run Jobs in `/home`**:
  - Do not run jobs against files in `/home`, including through symlinks that point into home. Running jobs against home degrades the metadata server for all users. Run on `/scratch`.
- **Scratch is Non-Backed-Up**:
  - Scratch file systems (`/scratch1`, `/scratch2`, `/scratch3-4`, `/gpfs5/purged`) are temporary and not backed up.
  - Durable outputs must be staged to project storage or archived.
- **HPSS & Long-Term Archiving**:
  - HPSS retains only **one single copy** of a file with no backup or recovery after deletion.
  - Compute nodes cannot reach HPSS; run transfers on front-end/service nodes with `module load hpss` (`module load hsi`).
  - Keep single files under 1 TB (files over 3 TB fail). Bundle small files with `htar`.

---

## 3. Queues and Limits

Check the target system's current queue, account, walltime, and node limits in the RDHPCS documentation and scheduler before submitting a job.
