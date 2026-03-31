# Contributing Guide

## Development Setup

1. Clone repository
2. Follow development instructions in `docs/runbooks/DEVELOPMENT.md`
3. Create a feature branch: `git checkout -b feature/your-feature`

## Code Standards

### Python

- Use type hints throughout
- Format with `black`
- Sort imports with `isort`
- Check with `flake8` and `mypy`
- Write unit tests for new logic

```bash
# Before committing
black src/
isort src/
flake8 src/
mypy src/
pytest
```

### TypeScript/React

- Use TypeScript strictly
- Format with Prettier (via Next.js defaults)
- Keep components small and focused
- Avoid prop drilling (use context/store)

## Testing

All new code should include tests:

```bash
# Run all tests
docker compose exec api pytest

# With coverage
docker compose exec api pytest --cov=src

# Specific test file
docker compose exec api pytest tests/test_auth.py
```

## Commit Messages

Use clear, descriptive commit messages:

```
feat: add lab launch endpoint
fix: correct role mapping in auth service
docs: update deployment guide
test: add auth service tests
refactor: extract database connection logic
```

## Pull Requests

1. Ensure all tests pass
2. Update documentation
3. Add entry to CHANGELOG if applicable
4. Request review from maintainers

## Reporting Issues

Use GitHub Issues with:
- Clear title
- Reproduction steps
- Expected vs. actual behavior
- Environment details (OS, Python version, etc.)

## Feature Requests

Use GitHub Discussions or Issues with:
- Clear use case
- Proposed solution (if any)
- Alternative approaches you've considered
