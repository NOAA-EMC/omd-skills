# Shell review

**Script preamble and safety**

- Interpreter declared explicitly (`#!/usr/bin/env bash` for bash-only scripts, `#!/bin/sh` only when the body is genuinely POSIX); never run a bash script with `sh script.sh`
- Choose shell options for the supported interpreter and check critical statuses explicitly. Consider `unset CDPATH` when `cd` is used and `LC_ALL=C` when output is parsed. Review the failure paths for pipelines and commands used in conditions.
- Cleanup via `trap cleanup EXIT` (and `INT TERM` for scripts that spawn processes); the variable the trap reads must be declared at **script scope**, not `local` inside a function, or the trap fires after it goes out of scope and `set -u` aborts the cleanup. Background work is tracked in a PID array and `wait`ed on with status checked
- Functions declare `local`/`declare` for every variable; scripts are sourceable for testing via the `if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then main "$@"; fi` guard

**Quoting, expansion, and control flow**

- Every expansion double-quoted: `"${var}"`, `"$@"`, `"${arr[@]}"`; `$*` and bare `$@` in assignments flagged
- `[[ ]]` (or `[ ]` under `sh`) with correct operator types — `-eq` for integers, `==` for strings; no `[` with `&&`/`||` inside; no unquoted glob-expansion risk on paths built from variables
- No parsing of `ls`; use globs or `find -print0 | while IFS= read -r -d '' f`. Filenames from users or job output treated as untrusted (leading `-` handled with `--`)
- Command substitution exit status preserved: `out=$(cmd) || die "cmd failed: $?"` rather than letting a failure yield an empty value that propagates
- Arithmetic via `(( ))`/`$(( ))` consistently; no `expr`; no string comparison used for versions or numbers
- `cd` always guarded (`cd -- "$dir" || die …`), no reliance on the caller's working directory, and paths derived from `$(dirname -- "${BASH_SOURCE[0]}")` rather than `$0`

**Inputs, portability, and security**

- Options parsed with `getopts` or a `while case` loop, long forms terminated by `--`, with `-h/--help` plus a usage function that exits `0` on request and non-zero on error; unknown options must not be ignored
- External tools verified with `command -v tool || die`; GNU-vs-BSD differences reviewed (`sed -i`, `date -d`/`-v`, `readlink -f`, `stat -c`/`-f`, `timeout`) when macOS or older systems are in scope
- No `eval` on untrusted or interpolated input; no `source`/`.` of a path built from user data; no `curl … | bash`; no `echo` of secrets and no `set -x` in code paths that log credentials or tokens
- Temp files/dirs only via `mktemp` (never `/tmp/name` guesses); output paths created with `mkdir -p` before writing; no writes into shared scratch without an ownership check

**HPC job scripts (Slurm/PBS)**

- Directives use the scheduler's own prefix (`#SBATCH` vs `#PBS`) consistently, and requested resources match what the script launches: `--ntasks`/`-n` vs the `srun`/`mpirun` count, `--cpus-per-task` vs `OMP_NUM_THREADS`, `--mem` vs measured use, `--time` vs the workload
- `module purge` before `module load`; the loaded compiler/MPI stack matches the one used to build the binary, and versions are pinned rather than floating to a default
- Scheduler environment used instead of hardcoded values (`$SLURM_JOB_ID`, `$SLURM_NTASKS`, `$SLURM_SUBMIT_DIR`, `$PBS_JOBID`, `$PBS_O_WORKDIR`); array tasks derive inputs from `%I`/`$PBS_ARRAY_INDEX` with the index range validated against the input list
- The application's exit status is captured and propagated so a failed rank does not report `COMPLETED`; stdout/stderr routed to per-job files (`%j`) to avoid interleaving on shared filesystems; staging in/out of scratch reviewed for cleanup and for collisions between array tasks

#### Examples

```bash
#!/bin/sh
# ❌ BAD: no safety flags, unquoted expansion, parsed ls, swallowed failure, unsafe temp
tmp=/tmp/myscript.$$
for f in `ls $dataDir/*.dat`; do
  echo processing $f
  grep "ERROR" $f >> $tmp || true
done
results=$(run_analysis $1)
eval "rm -rf $outdir"
```

```bash
#!/usr/bin/env bash
# ✅ GOOD: strict mode, quoted expansions, safe iteration, checked status, mktemp + trap
set -euo pipefail
unset CDPATH

usage() { printf 'usage: %s DIR OUTDIR\n' "$0" >&2; }

tmp_file=""                       # script scope so the EXIT trap can always see it
cleanup() {
  if [[ -n $tmp_file ]]; then rm -f -- "$tmp_file"; fi
}
trap cleanup EXIT INT TERM

main() {
  [[ $# -eq 2 ]] || { usage; exit 2; }
  local -r data_dir=$1 out_dir=$2

  command -v run_analysis >/dev/null || { echo "run_analysis not on PATH" >&2; exit 127; }
  [[ -d $data_dir ]] || { echo "no such directory: $data_dir" >&2; exit 1; }
  mkdir -p -- "$out_dir"

  tmp_file=$(mktemp) || exit 1

  local -a files=()
  local f rc results
  while IFS= read -r -d '' f; do files+=("$f"); done \
    < <(find "$data_dir" -maxdepth 1 -type f -name '*.dat' -print0 | sort -z)

  (( ${#files[@]} > 0 )) || { echo "no input files in $data_dir" >&2; exit 1; }

  for f in "${files[@]}"; do
    printf 'processing %s\n' "$f" >&2
    rc=0
    grep -c 'ERROR' -- "$f" >"$tmp_file" || rc=$?
    case $rc in
      0|1) : ;;                        # 1 = no matches, which is expected
      *)   echo "grep failed on $f" >&2; return "$rc" ;;
    esac
  done

  results=$(run_analysis -- "$data_dir") || { echo "analysis failed" >&2; return 1; }
  printf '%s\n' "$results" >"$out_dir/summary.txt"
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then main "$@"; fi
```

## Bash tests

- `shellcheck` clean in CI (with `-x` for sourced files, severity gates raised rather than lowered) and `bash -n` for a syntax pass on every script; suppression comments require a stated reason
- Tests with `bats-core` (or `shellspec`/`shunit2`); scripts are sourceable so functions are tested directly via the `if [[ "${BASH_SOURCE[0]}" == "${0}" ]]` main guard, and entry-point behaviour is tested by asserting exit code, stdout, and stderr separately
- External commands are faked, not mocked in-process: a test-local `bin/` prepended to `PATH` with stub `sbatch`, `srun`, `module`, `mpirun`, `rsync` scripts that echo their arguments and return a controlled status. Stubs assert the flags the script passed, not merely that they ran
- Each test uses `mktemp -d` for its workspace with `trap` cleanup; no test writes to the repo, `$HOME`, or shared scratch, and none depends on the developer's environment modules
- Failure paths are required: missing argument, unknown option, missing dependency (`command -v` fails), unreadable input, non-zero exit from the wrapped application, and interrupt/cleanup behaviour
- Matrix coverage: bash 3.2 (macOS default) and 5.x, plus `dash`/`sh` when POSIX compatibility is claimed; run with spaces, globs, and non-UTF-8 characters in filenames, and with `IFS`/locale varied
- HPC job scripts cannot execute in CI, so require a lint/verify step instead: directives parsed for consistency (task counts vs `srun`, `OMP_NUM_THREADS` vs `--cpus-per-task`, valid time format, pinned module versions) plus a documented smoke test on a debug/small partition
- Optional but valuable: `kcov`/`bashcov` line coverage for release-critical scripts, and a regression test added for every production incident a script caused
