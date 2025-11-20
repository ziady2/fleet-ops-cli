# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 3.1.x   | :white_check_mark: |
| 2.x.x   | :white_check_mark: |
| 1.x.x   | :x:                |
| < 1.0   | :x:                |

## Reporting a Vulnerability

If you discover a security vulnerability in fleet-ops-cli, please report it responsibly.

### How to Report

1. **Do NOT open a public issue** for security vulnerabilities.
2. Email the security team at: security@fleet-ops.dev
3. Include a detailed description of the vulnerability.
4. Provide steps to reproduce the issue if possible.
5. Include the version of fleet-ops-cli affected.

### What to Expect

- Acknowledgment of your report within 48 hours.
- A detailed response within 5 business days.
- Regular updates on progress toward a fix.
- Credit in the release notes (unless you prefer to remain anonymous).

### Disclosure Policy

- We follow a 90-day responsible disclosure timeline.
- We will coordinate with you on the disclosure date.
- We will release a patch before or on the disclosure date.

## Threat Model

### Authentication and Access Control

- All API operations require `SECRET_KEY` and `API_KEY` credentials configured via environment variables.
- `_check_access()` enforces credential validation before every read and write operation.
- Rate limiting prevents brute-force attacks with configurable windows and thresholds.

### Data Integrity

- All mutations go through `_guarded_write()` which enforces access control and rate limiting.
- Protected fields (`id`, `created_at`, `status`, `role`) cannot be modified through `update()`.
- Unknown fields are rejected to prevent mass-assignment attacks.
- Audit logging tracks all create, update, and delete operations.

### Input Validation

- String length limits prevent buffer-related issues and storage abuse.
- Required field validation ensures data completeness.
- Domain-specific validators enforce business rules (e.g., non-negative mileage).

### Path Traversal Protection

- File import and export operations validate paths using `os.path.realpath()`.
- Relative path components (`..`) are rejected before path resolution.
- Absolute paths require an explicit `base_dir` parameter for containment validation.
- Resolved paths must fall within the specified base directory.

### Error Handling and Information Disclosure

- `ErrorTracker._redact_traceback()` strips variable values from stack traces.
- Only file paths and line numbers are preserved in error reports.
- Sensitive data (credentials, PII) never appears in logs or error output.

### Dependencies

- Zero runtime dependencies (stdlib only) minimizes supply-chain attack surface.
- Development dependencies are pinned to exact versions in `requirements-lock.txt`.
- `pip-audit` checks for known vulnerabilities in CI.
- `bandit` performs static security analysis on all source code.
- Dependabot monitors for dependency updates.

## Security Best Practices for Operators

1. **Environment Variables**: Store `SECRET_KEY` and `API_KEY` in environment variables, never in code or version control.
2. **File Permissions**: Restrict access to the JSON storage directory.
3. **Backups**: Enable backup functionality and store backups securely.
4. **Monitoring**: Review audit logs regularly for suspicious activity.
5. **Updates**: Keep fleet-ops-cli updated to the latest supported version.
