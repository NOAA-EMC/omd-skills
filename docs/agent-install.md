# Agent Install Reference

`omd-skills` places this catalog's skills and, when selected, instruction files into a
project so local AI agents read them from the paths they already watch, and
records what it placed so a later run can refresh, protect your edits, or
remove it cleanly.

Run it from the target project or specify `--project`. The catalog travels with
the package, so the installed command needs no network access.

Install the packaged CLI (a self-contained wheel bundling the installer and
catalog):

```bash
pipx install git+https://github.com/NOAA-EMC/omd-skills.git
# or: uv tool install --from git+https://github.com/NOAA-EMC/omd-skills.git omd-skills
# or: pip install git+https://github.com/NOAA-EMC/omd-skills.git
omd-skills --list
cd ~/my-project && omd-skills --agents all
```

`omd-skills` takes exactly the arguments of `install.sh` (plus `--version`);
flags, subcommands, exit codes, and the `.omd/` record behave identically.
It requires `bash` at run time (Git Bash/WSL on Windows). Refreshing the
catalog means re-installing the package (`pipx upgrade omd-skills`), unlike
the clone workflow where `git pull` suffices — prefer a clone for active
development of the skills themselves.

Alternatively, use `/path/to/omd-skills/install.sh` from a repository clone in
place of `omd-skills`. The clone can serve multiple projects without a package
installation and without network access after cloning.

## Requirements

- Bash 3.2 or newer (macOS default and AFT RHEL bash are both fine).
- Standard POSIX tools: `find`, `sed`, `awk`, `cp`, `ln`, `shasum` **or**
  `sha256sum`.
- The packaged CLI also needs Python 3.8 or newer and a package installer. The
  clone's `install.sh` does not need Python for install, list, or uninstall.

## Usage

```bash
omd-skills [operations and flags]
```

| Flag | Meaning |
| --- | --- |
| `--agents <ids>` | Comma list of `claude`, `codex`, `opencode`, `gemini`, `cursor`, `copilot`, `kiro`, or `all`. Required with `--no-interactive`. |
| `--project <dir>` | Target project (default: current directory). |
| `--scope user` | Install globally under `$HOME` instead of a project (cannot be combined with `--project`). Same selection, refresh, and uninstall rules. |
| `--mode copy` | Snapshot the content into the project (safe if you will move or delete the clone later). |
| `--mode symlink` | Link into the catalog clone (default; live-updates as you `git pull`, but the clone must stay in place). |
| `--domains <csv>` / positional | Install only named domains (`hpc-skills`, `omd-standards`, …) or individual flat skills. `--list` shows names. |
| `--skills <csv>` | Install only the named individual skills, including skills within a domain; skip instructions by default. |
| `--instructions` | Include instructions with a selective skill install. |
| `--no-instructions` | Remove managed instructions for the selected agents. |
| `--skills-only` | Skip instruction delivery during install or refresh. With `--uninstall`, remove only skills. Existing instruction files, blocks, and ownership records are preserved. Cannot be combined with instruction flags. |
| `--no-interactive` | Never prompt; refuse anything ambiguous instead. |
| `--uninstall` | Remove (or de-tag) everything previously installed for the selected agents. |
| `--list` | Print the installable catalog and exit. |

Exit codes: `0` success · `2` usage error · `3` refusal (collision, foreign
`.omd`, your local edits were kept, install into the catalog clone itself) ·
`4` unexpected failure (partially-applied work is rolled back) · `5` duplicate skill names across the catalog.

Interactive mode detects which agents a project already uses
(`.claude/`, `AGENTS.md`, `.cursor/`, …), proposes them, and waits for your
confirmation before writing anything.

## What Lands Where

| Agent | Skills | Instructions |
| --- | --- | --- |
| Claude Code | `.claude/skills/<skill>/` | Managed block in `CLAUDE.md` |
| Codex | `.agents/skills/<skill>/` | Managed block in `AGENTS.md` |
| OpenCode | `.agents/skills/<skill>/` (shared) | Managed block in `AGENTS.md` (shared) |
| Gemini CLI | `.agents/skills/<skill>/` (shared) | Managed block in `GEMINI.md` |
| Cursor | `.agents/skills/<skill>/` (shared) | `.cursor/rules/*.mdc` (translated `applyTo:` → `globs:`, `alwaysApply` set false) |
| Copilot | `.github/skills/<name>/` (verbatim catalog tree) | `.github/instructions/*.instructions.md` (byte-identical to the catalog) |
| Kiro | `.kiro/skills/<skill>/` | `.kiro/steering/omd-*.md` (translated to Kiro steering) |

Skills from several clients share one path when the agent documentation agrees
on it (e.g. Codex, OpenCode, Gemini CLI, and Cursor all read
`.agents/skills/`); the install record keeps the list of agents per path, so an
uninstall for one client only strips that tag while the others still use it.

Domain-level license and attribution material (`LICENSE`, `NOTICE`,
`ATTRIBUTION.md`) is installed next to each skill in `copy` mode, so flattened
skills keep their provenance even inside your project.

### Keep a small global skill set

Start with the skills you reuse across repositories. Use `--skills-only` to skip managed instructions. Each installed skill still adds a discovery entry in clients that expose skills to the model.

```bash
omd-skills --scope user --agents codex --mode copy \
  --skills-only --skills git-commit,pr-review --no-interactive
```

Add language, build, and domain skills in the projects where you use them. For example, from a Fortran model checkout:

```bash
omd-skills --agents codex --mode copy \
  --skills fortran-guidance,hpc-fortran-perf,cmake-hpc,scientific-libraries \
  --no-interactive
```

A scoped global install preserves skills outside the selection. To trim an existing global setup, use `--scope user --skills-only --uninstall --skills NAME[,NAME...]` with your agent selection to remove the skills you no longer need. A regular refresh in the original scope replaces unedited managed instructions with shorter versions and preserves local edits.

### User scope (`--scope user`)

With `--scope user` the same engine installs under `$HOME`, and the install
record lives at `~/.omd/omd-skills.lock`:

| Agent | Skills | Instructions |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/<skill>/` | Managed block in `~/.claude/CLAUDE.md` |
| Codex | `~/.agents/skills/<skill>/` (shared) | Managed block in `~/.codex/AGENTS.md` |
| OpenCode | `~/.agents/skills/<skill>/` (shared) | Managed block in `~/.config/opencode/AGENTS.md` |
| Gemini CLI | `~/.agents/skills/<skill>/` (shared) | Managed block in `~/.gemini/GEMINI.md` |
| Cursor | `~/.agents/skills/<skill>/` (shared) | Skipped: user rules are managed in the Cursor settings UI (User Rules), not in a file |
| Copilot | `~/.copilot/skills/<name>/` | `~/.copilot/instructions/*.instructions.md` (byte-identical; read by Copilot CLI and VS Code) |
| Kiro | `~/.kiro/skills/<skill>/` | `~/.kiro/steering/omd-*.md` |

Notes:

- `CODEX_HOME` or `COPILOT_HOME` set to a non-default location skips that
  agent with a warning; user scope only writes under `$HOME`.
- `$HOME` may contain the catalog clone, but any managed destination that
  overlaps the catalog is refused (exit 3), as are foreign `~/.omd/` state
  and unowned pre-existing destinations.
- Refresh, local-edit protection, shared-path tagging, and uninstall behave
  exactly as in project scope.

## The Install Record: `.omd/`

Installed projects get a small bookkeeping directory:

```
.omd/
├── omd-skills.lock       # one JSON line per managed path (add to .gitignore)
└── omd-skills.lock.d/    # staged copies used for drift detection
```

On the next install, refresh, or uninstall, a recognized `.ompd/` install
record and its staged files are migrated to `.omd/`. Other files, including
session reports, are preserved. If both directories contain install records,
the installer refuses the migration until the conflict is resolved.

An install record named `genesis.lock` under `.omd/` can still have
`genesis-skills` managed-block markers. The next `install.sh` run adopts them:
the record is renamed to the names above and each managed block is rewritten
with the current markers, without touching any other line of the file. Uninstall
strips either generation of markers.

Keep the staging directory with the lock: older skill hashes did not record
symlinks or executable permissions, so the installer needs the staged snapshot
to verify an old copy before upgrading its hash. If the snapshot is missing or
differs, the installer treats the copy as locally edited instead of replacing
or deleting it. New skill hashes also track symlink targets and executable bits.

The lock and staging files are local installer state. Removing them disables
managed updates and uninstall. Keep `.omd/sessions/` if you need the reports.
Ignore the installer state in Git. Track session reports separately if appropriate
for your project.

### Workflow artifacts

Use Python 3.8 or newer to start a new workflow folder:

```sh
omd-skills session "Halo exchange" --project .
# From a clone
/path/to/omd-skills/install.sh session "Halo exchange" --project .
```

A standalone installation of the porting skill can instead run its bundled
`scripts/session_artifacts.py` with Python and the same name and `--project`
arguments. It does not require an MCP server or an installer command on PATH.

The command prints the path, for example `.omd/sessions/001-halo-exchange/`,
and seeds `spec.md`, `plan.md`, `research.md`, and `quickstart.md`. Resume by reusing
that folder. Record checkpoint summaries as `checkpoint-001.md` and so on.
Use `report.md` for the final summary or combined final checkpoint.
When ChiefPort creates the folder, use the returned `artifact_dir` instead of
allocating another. If OMD Skills created the folder first, pass it as
`artifact_dir` when initializing the corresponding ChiefPort campaign or
session, and link ChiefPort's generated evidence in the consolidated report.

### Refresh rules

Re-run the same command any time (e.g. after `git pull` in the clone):

- Paths whose catalog content changed are rewritten.
- Unchanged paths are left untouched (`unchanged` in the summary).
- Paths **you edited in the project** are never silently clobbered:
  interactive mode asks per file (`y` replaces, `n` keeps your version and the
  installer exits `3`); `--no-interactive` always keeps your version.
- Skills that disappeared from the selected catalog scope are removed from the
  project — but only inside `--domains` scopes you asked about, and never a
  file you edited.

## Uninstall

```bash
omd-skills --agents codex --uninstall        # just Codex's claim
omd-skills --agents all --uninstall          # everything
```

- `copy` mode deletes skill directories only when the directory still matches
  what the installer wrote; foreign or hand-edited files inside make it keep
  the directory (with a warning) and drop the record entry.
- Managed blocks (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`) are stripped marker by
  marker; a host file that existed before install survives with your prose.
- Shared paths lose only the named agent's tag until no other agent references
  them.
- When the last entry goes, the installer removes its lock and staging files. It preserves `.omd/sessions/` and any other files it does not manage.

## Coexistence and Collisions

If a destination path already exists in the project and is not owned by this
installer, the run **refuses** (exit `3`) before writing anything — your files
are never overwritten. Move or rename the conflicting entry (or choose another
agent set) and re-run.

Installing into the catalog itself is refused the same way — that covers the
clone directory, the packaged payload under site-packages, any project that
contains the catalog or sits inside it (for a packaged install this includes
`$HOME`), and a project with a `.omd/` directory this installer did not
create. Point `--project` at your own project, or `cd` into it, and re-run.

`--scope user` is the supported way to install under `$HOME`: it bypasses the
whole-target containment refusal and instead checks each managed destination
against the catalog individually.

## Notes and Limitations

- `symlink` mode links into your clone: keep the clone where it is, or
  re-install with `copy` before deleting it.
- Copilot skills land in the repository-native `.github/skills/` location
  (verbatim copies, same rules as other agents); instruction files are
  copied unchanged to `.github/instructions/`.
- Cursor rules are generated with `alwaysApply: false` so they act as
  suggested instructions on matching files, not forced context.
- Kiro receives universal instructions as `inclusion: always` and scoped instructions as `inclusion: fileMatch`. Use `--scope user --agents kiro --skills-only --skills git-commit,pr-review` for a small global install. See Kiro's [skills](https://kiro.dev/docs/skills/) and [steering](https://kiro.dev/docs/steering/) documentation.
- The tool is offline by design: it reads only the catalog clone.
