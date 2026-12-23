# Getting Started

OMD Skills is a collection of reusable Agent Skills for ocean and atmosphere modeling and broader scientific workflows.
There is nothing to compile at the repository root.

## Install the CLI

With Python and `pipx` available, install the CLI and its bundled catalog:

```bash
pipx install git+https://github.com/NOAA-EMC/omd-skills.git
```

Installation downloads the package; subsequent use of the installed CLI is
offline. See the [installer reference](agent-install.md) for alternatives and
runtime requirements.

## Use The Skills Catalog

The repository organizes skills under `skills/<domain>/<skill>/`.
Most agent clients expect each skill to be a direct child of a configured skills directory, so you can install the catalog with the repository tooling or expose the bundled `skill-search` helper.

### Option 1: Install Into Your Project (recommended)

Run `omd-skills` from the project you want to equip. It flattens skills into
the location each agent reads, adapts the `.github/instructions/` files, and
keeps a record in `.omd/omd-skills.lock` so re-runs, updates, and uninstalls stay
safe:

```bash
omd-skills --agents all --mode copy
omd-skills --list          # preview the catalog
omd-skills --uninstall     # remove what was installed
```

Alternatively, clone the repository and invoke its installer from the target
project using `/path/to/omd-skills/install.sh` in place of `omd-skills`.

See [agent-install.md](agent-install.md) for per-agent paths, modes, and how
refresh/uninstall handle local edits.

### Option 2: Flatten Skills Manually

From a repository clone, for a single directory without an install record, the `unpack.sh` helper
copies or symlinks skills into your agent's skills directory.

```bash
export SKILLS_DIR="$HOME/.agents/skills"
./unpack.sh --target "$SKILLS_DIR" --mode copy
```

### Option 3: Use `skill-search`

From the catalog checkout, the `skill-search` helper can expose the catalog through a single symlink:

```bash
export SKILLS_DIR="$HOME/.agents/skills"
mkdir -p "$SKILLS_DIR"
ln -s "$PWD/skill-search" "$SKILLS_DIR/skill-search"
```

It discovers the catalog from a sibling `skills/` directory by default, or you can point it at another root with `--central-root` or the `SKILL_SEARCH_CENTRAL_ROOT` environment variable.

## Confirm the installed files

After installing for a specific client, check its skills directory in the [installer reference](agent-install.md#what-lands-where). For example, for a Codex project installation, run from the target project:

```bash
ls .agents/skills
```

Then ask your agent for a task in the [skill catalog](skill-catalog.md), such as an evidence-backed documentation review. The installer places files; it does not verify that a particular client has loaded them. If the agent does not find a skill, check the destination and your client's current discovery and refresh instructions.

## Next Steps

- Read [Instruction and Catalog Maintenance](instruction-maintenance.md) when changing instructions or reviewing domain guidance.
- Read [Documentation Maintenance](documentation-maintenance.md) to use the OMD documentation skill and connect it to your repository's chosen GitHub Actions agent runner.

- Read the root `README.md` for the full project overview.
- See `CONTRIBUTING.md` for contribution guidelines and issue reporting.
- See `skill-search/README.md` for details on the catalog helper and its JSON output.
- See `docs/agent-install.md` for the installer reference.
- See `.github/instructions/` for the VS Code Copilot code-review and Makefile instructions.
- See `Makefile` for the local lint and test commands (`make lint`, `make test`, and `make test-cov`).
- See `skill-search/search_example/requirements.txt` if you want to run the demo example.

## Global instructions

A full catalog install includes global review instructions by default. An
install using `--skills` skips them unless `--instructions` is supplied.
Use `--no-instructions` to remove managed instructions for the selected agents.
A selective install that omits both flags preserves any existing managed
instructions. For example:

```bash
omd-skills --agents codex --skills slurm --instructions --no-interactive
```
