# HPC review examples

#### Critical Issue (Fortran numerics)
````markdown
**🔴 CRITICAL - Correctness: Exact floating-point comparison in the convergence check**

Line 210 tests `if (residual == 0.0)` to detect convergence. A residual computed in
`real(real64)` will essentially never be exactly zero, so the loop always runs to
`max_iter` and the solver silently reports non-convergence.

**Why this matters:**
Floating-point equality is unreliable, and with `-ffast-math` or a different reduction
order the result changes between runs, breaking reproducibility across rank counts.

**Suggested fix:**
```fortran
! Instead of:
if (residual == 0.0) exit

! Use a documented tolerance and guard against NaN:
if (residual /= residual) then
  write (error_unit, '(a)') 'solve: residual is NaN'
  stop 1
end if
if (residual <= tol) exit
```

**Reference:** ISO/IEC 10967 (Language-Independent Numerics); NAG Fortran `-C=fp` checks
````

#### Important Issue (HPC/Bash)
````markdown
**🟡 IMPORTANT - Testing: Job script requests resources it does not use**

`run_solver.sh` requests `--ntasks=64` and `--cpus-per-task=8`, but launches with
`srun -n 16 ./solver` and never sets `OMP_NUM_THREADS`, so 48 ranks worth of paid
allocation stay idle and OpenMP oversubscribes the node.

**Why this matters:**
Mismatched requests either waste queued capacity on shared systems or cause thread
oversubscription that makes the run slower than a serial build, and the job will not
reproduce on a system with a different tasks-per-node layout.

**Suggested fix:**
```bash
#SBATCH --ntasks=16
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G

export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:?set by Slurm}"
export OMP_PLACES=cores
export OMP_PROC_BIND=close

srun --ntasks="${SLURM_NTASKS}" --cpus-per-task="${SLURM_CPUS_PER_TASK}" \
  ./solver --input "${input_file}" --output "${output_file}"
status=$?
exit "$status"
```

**Reference:** Slurm documentation on `--cpus-per-task` and OpenMP binding
````

