# Use a skill

## Choose a capability

Browse the [skill catalog](skill-catalog.md), or list names from the repository checkout:

```bash
./install.sh --list
```

For search by description, use the separate [skill-search helper](https://github.com/NOAA-EMC/omd-skills/tree/develop/skill-search). Skill selection and explicit invocation vary by agent client. A skill is guidance for the agent, not a guarantee that the client has the tools or permissions it needs.

## Ask for a concrete outcome

Give the agent the repository or files, your goal, and constraints such as the target machine or whether you want a review or an edit. For example:

> Review this repository's documentation against the code and report gaps with evidence. Do not edit files.

Or:

> Help me draft a Slurm job for Hera. Ask me for missing resource requirements and explain what I should verify before submitting it.

The [catalog](skill-catalog.md) includes an example request for each skill. Adjust the request and check the relevant `SKILL.md` for current details. Explicitly authorize external changes such as issue creation or publishing when you want them.

## Check the result

1. Confirm the agent worked on the intended project and understood the scope.
2. Review its cited source files, assumptions, prerequisites, and any proposed changes.
3. Check what it actually tested and what remains unverified. A successful script or test does not establish scientific validity.
4. For HPC and operational work, verify current system policies, accounts, queues, and resource requests with authoritative operator guidance before submitting work.

If the agent does not see an installed skill, verify the destination in the [installer reference](agent-install.md), then follow your client's refresh instructions. Client behavior is not tested by `install.sh`.
