# Contributing to Fleet Operations CLI

Thank you for your interest in contributing to Fleet Operations CLI! This document provides guidelines for contributing to this project.

## Getting Started

1. Fork the repository
2. Clone your fork locally
3. Create a feature branch from `main`
4. Install development dependencies:

```bash
pip install -r requirements-lock.txt
pip install -e .
```

## Development Workflow

### Code Style

- Use `black` for code formatting (line length 79)
- Use `isort` for import sorting (profile: black, line length: 120)
- Follow PEP 8 guidelines
- Use type hints where possible

### Running Checks

Before submitting a pull request, run all checks:

```bash
# Format check
black --check src/ tests/
isort --check-only --profile black --line-length 120 src/ tests/

# Lint
flake8 src/ tests/

# Type check
mypy src/

# Tests
pytest tests/ -v --cov=src --cov-fail-under=80

# Security
bandit -r src/ -ll
pip-audit
```

### Writing Tests

- Every domain module must have a corresponding test file
- Tests should cover: creation, validation, mutations, error cases, pagination, and audit trails
- Use the `tmp_storage` and `default_config` fixtures from `conftest.py`

### Commit Messages

Use conventional commit format:

```
type(scope): description
```

Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf`, `ci`, `style`

Examples:
- `feat(vehicles): add mileage tracking`
- `fix(storage): handle corrupt JSON gracefully`
- `test(drivers): add license validation tests`

## Architecture Rules

When adding new domain managers:

1. Extend `BaseManager` and set `COLLECTION_NAME`
2. Implement `_validate_data()` with required field and string length checks
3. Implement `_allowed_fields()` returning the exact set of updatable fields
4. Use `_guarded_write()` for all mutations
5. Call `_audit()` after every write operation
6. Use `list_unbound()` for queries, never `self.storage.load()` directly
7. Keep `health.py` read-only

## Reporting Issues

Please include:
- Python version
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Error messages or tracebacks

## Pull Request Process

1. Update tests for any new functionality
2. Ensure all checks pass
3. Update documentation if needed
4. Request review from a maintainer

