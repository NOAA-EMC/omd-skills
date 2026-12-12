# Quality and verification review

- Check that changed behavior matches the request and preserves public contracts. Verify defaults, errors, cleanup, ownership, caller expectations, and repeatability. Separate style preferences from defects.
- Check that tests exercise the changed entry point, edge conditions, and meaningful failure paths. Use the repository's test commands and supported configurations. Verify assertions against an expected result or trusted baseline.
- Review numerical results with documented tolerances, or bitwise checks where required. Check relevant supported thread, rank, accelerator, and precision configurations when a change can affect them.
- Ask for representative before-and-after evidence for performance claims. Check end-to-end cost, hot-path allocations, I/O and communication, and any change to reproducibility.
- Verify changes to interfaces, options, configuration, outputs, and build instructions against the accompanying documentation. Apply project standards and use the EE2 skill when NCO operational delivery is in scope.
