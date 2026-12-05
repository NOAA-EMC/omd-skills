# SkillEvaluator review

The six skills were checked with SkillEvaluator 1.2.1, SkillSpector 2.13.6,
and Gitleaks 8.30.0. Review the current report after any change; these notes
are not a security approval or a suppression of findings.

- SkillSpector's incomplete-reference findings include paths for files created
  in a consuming project, such as `docs/`, `scripts/`, and generated build
  outputs. These are not bundled files. References to files under `templates/`
  and `references/` should resolve inside their individual skill directories.
- SkillSpector previously read Markdown delimiters in examples and Python
  diagnostic strings as shell syntax. The examples now use clear prose and
  the validators still generate Markdown tables with simpler cell contents.
- The Sphinx migration and Doxygen guides now use simpler code formatting.
  Standalone scans inspect all their files; project-specific reference caveats
  remain because the referenced files exist in the consuming project.
- The Doxygen converter's `plist` variable names parameter-list XML elements;
  it is not a persistence mechanism. The example CI installs operating-system
  packages using `sudo apt-get` on a GitHub-hosted Ubuntu runner; this is an
  explicit elevated installation step, not a requirement to run documentation
  builds as root.
- The Diátaxis checker calls `git hash-object` with an argument list, an
  option terminator before the file path, and no shell. The Mermaid validator likewise invokes `mmdc` with an argument list.
  Their inputs and generated files still need review in the consuming project.
- The evaluator flagged example documentation links as missing because those
  destinations belong to hypothetical projects. They are labelled as examples.
- Tool scope varies by agent runtime. No `allowed-tools` grants have been added
  merely to silence scanner warnings; users should review runtime permissions.

The Diátaxis example error `FATAL: npx must be odd` refers to a grid-size
parameter; it is not an invocation of the Node.js `npx` command.
