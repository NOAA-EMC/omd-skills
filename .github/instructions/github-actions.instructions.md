---
description: GitHub Actions CI/CD review guidelines (security hardening, efficiency, runtime upgrades)
applyTo: ".github/workflows/*.{yml,yaml}"
---

# GitHub Actions CI/CD Review Guidelines

*Source: [github-actions-hardening](../../skills/github-actions-hardening/SKILL.md), [github-actions-efficiency](../../skills/github-actions-efficiency/SKILL.md), and [github-actions-runtime-upgrade-conventions](../../skills/github-actions-runtime-upgrade-conventions/SKILL.md) skills.*

## 1. Security Hardening & Threat Model

In GitHub Actions workflows (`.github/workflows/*.yml`), **`${{ <expr> }}` is expanded by the runner into the script before the shell executes it.**

### Script Injection Sinks

- Never interpolate attacker-controllable expressions directly inside `run:` or `actions/github-script`:
  - `github.event.pull_request.title`, `github.event.pull_request.body`, `github.head_ref`
  - `github.event.issue.title`, `github.event.issue.body`, `github.event.comment.body`
  - `github.event.commits.*.message`, `github.event.head_commit.*`
- **Safe Pattern**: Pass values through intermediate environment variables:

  ```yaml
  # BAD: Direct script injection sink
  - run: |
      echo "Title: ${{ github.event.pull_request.title }}"

  # GOOD: Safe intermediate environment variable
  - env:
      PR_TITLE: ${{ github.event.pull_request.title }}
    run: |
      printf 'Title: %s\n' "$PR_TITLE"
  ```

### Privileged Triggers & Untrusted Code Execution

- Classification of trigger trust:
  - `pull_request` from a fork typically receives a read-only token and no repository secrets. Check repository and organization settings, especially for private repositories.
  - `pull_request_target`, `workflow_run`, and `issue_comment` can run in a trusted repository context. Actual token scopes and secret availability depend on the event, repository settings, job permissions, and environment protections. Treat data originating from untrusted contributions as untrusted after a trigger boundary.
- **Critical Violation**: Never check out and execute fork code (`ref: ${{ github.event.pull_request.head.sha }}`) in a privileged workflow. Apply the same trust boundary to artifacts, caches, and other inputs consumed by that workflow.

### Third-Party Action Pinning (Supply Chain Safety)

- Follow the repository or organization pinning policy. Pin third-party actions to a verified full commit SHA from the action's repository. Prefer full SHA pins for all external actions and reusable workflows.
- Append a human-readable comment with the release version:

  ```yaml
  # BAD: Mutable tag
  - uses: softprops/action-gh-release@v1

  # GOOD: Pinned 40-character SHA
  - uses: softprops/action-gh-release@c062e08bd532815e2082a85e87e3ef29c3e6d191 # v2.0.8
  ```

### Least-Privilege Permissions

- Specify top-level `permissions: {}` (deny-all) or `contents: read`, then grant required scopes per job.
- Flag any `permissions: write-all` as over-scoped.

---

References: [GitHub Actions events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [setup-python](https://github.com/actions/setup-python), and [setup-uv](https://github.com/astral-sh/setup-uv).

## 2. CI Efficiency & Cost Optimization

- **Concurrency Cancellation**: Cancel superseded in-flight runs on PR branches:

  ```yaml
  concurrency:
    group: ${{ github.workflow }}-${{ github.ref }}
    cancel-in-progress: ${{ github.event_name == 'pull_request' }}
  ```

- **Dependency Caching**: Cache dependencies using lockfile-keyed hashes:
  - Python: use `actions/setup-python` with `cache: 'pip'` for pip. For uv, use `astral-sh/setup-uv` with `enable-cache: true` and a `cache-dependency-glob` matching the project's lockfile, such as `uv.lock`.
  - CMake / Cpp: Cache build tools with hash keys derived from CMakeLists.txt or spack.lock.
- **5 Efficiency Guardrails**:
  1. Never hide required validation (release, schema, or integration tests).
  2. Do not reduce parallelism without justification.
  3. Preserve only documented matrix legs.
  4. Write-back jobs (formatters, bots) must use opt-in triggers.
  5. Keep repo changes separate from org-level settings.

---

## 3. Runtime Upgrades

- When updating actions to resolve runtime deprecation warnings (e.g. Node 16 -> Node 20):
  - Upgrade one action (or closely coupled group) at a time per commit.
  - Pin the updated action to its latest stable release commit SHA with trailing `# vX.Y.Z` comment.
  - Confirm workflow execution and outputs remain unchanged.
