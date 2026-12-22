# Security review

Read this guide when code crosses a trust boundary, handles sensitive data, or invokes external tools.

- Separate untrusted values from commands and queries. Use argument arrays, parameterized queries, and validated paths. Keep authorization checks close to the affected resource.
- Keep credentials and sensitive input out of source, logs, fixtures, and errors. Use the project's secret storage and redact sensitive fields before logging.
- Use safe parsers for untrusted content and enforce input size, type, and resource limits where they matter. Use maintained libraries for cryptography and validate transport security.
- Check failure cases, access denial, and malformed input with the project's tests. Document the affected boundary and observable consequence in each finding.
