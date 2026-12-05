# How the catalog works

A skill is a directory containing `SKILL.md` and, when needed, supporting references, scripts, or templates. The file describes when and how an agent should approach a task. Clients vary in how they discover and invoke skills; not every skill works in every client or without external dependencies.

The repository contains three related kinds of material:

- **Skills** live under `skills/`, including standalone skills and skills grouped into domains. The installer flattens them into client-facing locations.
- **Instruction files** under `.github/instructions/` supply project guidance in client-specific forms. The installer handles these alongside skills.
- **skill-search** is a separate helper that discovers and searches a central catalog and optional user roots. See its [README](https://github.com/NOAA-EMC/omd-skills/tree/develop/skill-search).

The managed installer records what it places in `.ompd/` so it can detect local changes and support refresh or removal. See the [installer reference](agent-install.md) for the precise behavior and client paths. The manual `unpack.sh` path has different replacement and record behavior.

The catalog contains guidance, not a model or a universal tool runtime. Review each skill's source and the agent's output, especially when work requires external access, scientific judgment, or changes to shared systems.
