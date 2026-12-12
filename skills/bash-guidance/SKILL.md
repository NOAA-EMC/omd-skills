---
name: bash-guidance
description: Use when writing, editing, or reviewing Bash and POSIX shell scripts, command-line helpers, or job wrappers. Covers shell compatibility, quoting, status propagation, temporary files, and validation.
---

# Bash and shell guidance

Follow the project's supported shell and deployment environment. Use Bash features in Bash scripts and POSIX syntax where portability is required. Follow the project's style or the [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html) where it fits.

- Use a shebang for the intended interpreter. Keep substantial executables organized around a main function. Sourceable libraries should avoid executing work when loaded.
- Quote expansions, preserve arguments with `"$@"`, and use Bash arrays for command arguments when Bash is supported. Pass data as arguments rather than building shell code from strings.
- Check critical commands and pipelines and propagate their exit status. Choose strict options appropriate to the shell and handle expected failures explicitly.
- Use securely created temporary paths and arrange cleanup. Keep configuration, inputs, outputs, and diagnostics explicit.
- Run the project's documented checks. Use `bash -n` for Bash syntax and ShellCheck where configured. Test failures, empty inputs, and paths with spaces where relevant.

For WCOSS or NCO operational delivery, use the `ee2-standards` skill for J-jobs, production environment variables, logging, and output placement. Use the scheduler and site guidance for batch jobs.
