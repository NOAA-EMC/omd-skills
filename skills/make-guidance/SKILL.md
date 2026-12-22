---
name: make-guidance
description: Use when writing or reviewing GNU Makefiles and .mk files. Covers dependencies, recipes, variable overrides, parallel builds, portability, and verification.
---

# GNU Make guidance

Preserve the project's existing targets, variables, Make version, toolchain, and deployment requirements.

- Make dependencies explicit so incremental and parallel builds remain correct. Use order-only prerequisites for directories where appropriate.
- Preserve command-line overrides and existing toolchain conventions. Keep compile, link, and library flags in their intended variables.
- Check error propagation through recipes. Confirm dry runs, clean builds, and incremental rebuilds with the project's documented targets.
- For rule patterns, variable expansion, recipe examples, and common pitfalls, read `references/makefile-practices.md`. For NCO operational delivery, use `ee2-standards`.
