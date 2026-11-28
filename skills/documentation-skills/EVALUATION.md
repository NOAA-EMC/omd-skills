# SkillEvaluator review

The six skills were checked with SkillEvaluator 1.2.1, SkillSpector 2.13.6,
and Gitleaks 8.30.0. Review the current report after any change; these notes
are not a security approval or a suppression of findings.

- SkillSpector's incomplete-reference findings include paths for files created
  in a consuming project, such as `docs/`, `scripts/`, and generated build
  outputs. These are not bundled files. References to files under `templates/`
  and `references/` should resolve inside their individual skill directories.
- AE1 findings for `writing-craft.md`, `diataxis_check.py`, and
  `validate_mermaid.py` report `static_parse_limit`: the scanner could not
  resolve an expression. The findings do not establish that the content
  attempts to evade analysis. Review the cited source and rerun the scan.
- The Sphinx migration guide contains shell examples and project-specific
  paths; its reported unresolved expansion boundary requires manual review.
- The Doxygen converter's `plist` variable names parameter-list XML elements;
  it is not a persistence mechanism. The example CI installs operating-system
  packages using `sudo apt-get` on a GitHub-hosted Ubuntu runner; this is an
  explicit elevated installation step, not a requirement to run documentation
  builds as root.
- The Diátaxis checker calls `git hash-object` with an argument list, an option terminator before the file path, and no
  shell. The Mermaid validator likewise invokes `mmdc` with an argument list.
  Their inputs and generated files still need review in the consuming project.
- The evaluator flagged example documentation links as missing because those
  destinations belong to hypothetical projects. They are labelled as examples.
- Tool scope varies by agent runtime. No `allowed-tools` grants have been added
  merely to silence scanner warnings; users should review runtime permissions.

SkillSpector 2.13.7 was also checked against the Sphinx migration skill; its
static analysis remained partial (75% file coverage), as in 2.13.6.
