---
description: Mandatory post-implementation pre-commit and test coverage gate execution
applyTo: "**/*"
---

# Post-Implementation Pre-Commit & Coverage Gate Rule

After completing any code, configuration, skill, rule, or documentation implementation in a repository that configures these gates, you MUST execute the repository's pre-commit hooks and test/coverage gate before concluding your turn or committing changes:

1. **Run Pre-Commit Hooks Across All Files**:
   ```bash
   pre-commit run --all-files
   ```
   - Use the project's documented runner (for example `uv run pre-commit run --all-files` in uv-managed projects).
   - If any hook modifies files or fails, resolve all issues and re-run the hooks until every hook passes cleanly.

2. **Run the Project's Test Suite & Configured Coverage Gate**:
   - Run the project's documented test command (for example `pytest` or `python3 tools/run_tests.py`).
   - When a coverage gate is configured (e.g. `--cov-fail-under` in the project's pytest/coverage configuration), meet the project's configured threshold; do not invent or lower one.
