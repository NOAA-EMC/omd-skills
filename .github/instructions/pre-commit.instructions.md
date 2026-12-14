---
description: Run the project's documented pre-commit, test, and coverage gates
applyTo: "**/*"
---

# Repository verification gates

Use the project's documented verification commands and runner. Run the configured pre-commit hooks and test checks appropriate to the change. Use the full-repository hook invocation when required by project policy. For example, a project may document `uv run pre-commit run --all-files`.

Use the project's configured coverage threshold where applicable. Review any hook-generated changes before committing. Report which gates passed, failed, or could not run.
