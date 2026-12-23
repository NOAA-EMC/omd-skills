---
name: git-flow-branch-creator
description: Use when choosing and creating a Git Flow or NCO EE2 branch using the repository's actual remote branches and delivery conventions.
---

# Git Flow branch creator

Inspect `git status --short`, staged and unstaged diffs, `git symbolic-ref refs/remotes/origin/HEAD`, and `git branch -r`. Identify the actual default and integration branches; never assume `master`. Do not overwrite changes or switch away from work that would be lost. If the base or intended change is unclear, ask before creating a branch.

## NCO EE2 / UFS operational mode

Consider this mode when the repository contains NCO vertical structure such as `ecf/`, `jobs/`, `scripts/`, `ush/`, and `versions/`, or remote `release/v*` branches. Confirm the applicable delivery policy with the user when evidence is ambiguous. Consult the EE2 code-delivery reference.

- Upgrade delivery: `release/vX.Y` or `release/<model>.vX.Y` for multiple models.
- Development: `feature/<short_description>`.
- Routine maintenance: `bugfix/<short_description>`.
- Critical production correction: `hotfix/<short_description>`.

Choose the base from the actual integration or operational branch and the team's delivery rules. Version and tagging decisions for maintenance require NCO and development team agreement.

## Standard Git Flow mode

For general software, use `feature/<description>` and `release/<version>` from the existing integration branch, and `hotfix/<description>` from the actual production/default branch. Follow documented repository conventions if they differ. Merge targets and release tags depend on local policy.

## Execute

1. Classify the changes, choose a concise name, and check local and remote branch collisions.
2. Verify the chosen base exists and that switching preserves uncommitted work.
3. Create and switch to the branch when requested; report the name, base, and any uncertainty. Do not push or merge without authorization.
