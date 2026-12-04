# Contributing to TubePilot AI (`tubepilot-ai`)

Thank you for contributing to TubePilot AI!

## Branching Model
- `main`: Production-ready releases (`v*`). Protected; deploys automatically after approved merges.
- `develop`: Active integration branch for features and fixes.
- `feat/<topic>` or `fix/<topic>`: Short-lived feature/bugfix branches opened via PR against `develop`.

## Security & Privacy Rules
- **Never commit** `.env`, OAuth client secrets, Fernet keys, refresh tokens, or private user media files.
- **Never bypass** YouTube API quotas, Google OAuth scopes, or user upload authorization gates.
- All PRs must pass `pytest` (`backend/tests`) and `npm run build` (`frontend/`).

## Local Development Checks
```bash
# Backend tests
python -m pytest backend/tests -v

# Frontend typecheck, lint, and production build
cd frontend && npm run build
```
