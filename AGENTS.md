# AGENTS.md

## Cursor Cloud specific instructions

### Project Overview

FortiLink Dash is a two-service web application for monitoring Fortinet FortiGate firewalls:

| Service | Tech | Port | Dev Command |
|---------|------|------|-------------|
| Backend | FastAPI (Python 3.11+) | 8000 | `cd FortiLink-Dash-Backend && source .venv/bin/activate && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` |
| Frontend | Next.js 15 (TypeScript) | 9002 | `cd FortiLink-Dash-Frontend && npm run dev` |

### Running Services

- **Backend** starts without a real FortiGate device — the `/api/fortigate/health` endpoint returns `{"configured": false, "reachable": false}` gracefully.
- **Frontend** proxies `/api/fortigate/*`, `/api/users/*`, and `/api/analytics/*` to the backend via `next.config.ts` rewrites.
- No database is required for basic FortiGate monitoring features. MySQL is only needed for user management and analytics endpoints.

### Lint / Typecheck

- `npm run lint` (in `FortiLink-Dash-Frontend/`) — runs `next lint` using `eslint.config.mjs`.
- `npm run typecheck` (in `FortiLink-Dash-Frontend/`) — runs `tsc --noEmit`.
- The existing codebase has ~6 pre-existing ESLint errors (mostly React hooks warnings). These are not regressions.

### Environment Files

- `FortiLink-Dash-Backend/.env.local` — FortiGate credentials, CORS origins. Copied from `.env.example` during setup.
- `FortiLink-Dash-Frontend/.env.local` — `NEXT_PUBLIC_API_URL=http://127.0.0.1:8000`. Copied from `.env.example` during setup.

### Gotchas

- `python3.12-venv` must be installed (`apt install python3.12-venv`) before creating the backend venv.
- ESLint requires `eslint` and `eslint-config-next` as devDependencies plus an `eslint.config.mjs` file (created during setup) for `next lint` to work.
- The frontend dev server uses Turbopack (`--turbopack` flag) for faster compilation.
- The backend's `load_env()` is called both at module import time and during lifespan startup, so `.env.local` changes require a restart even with `--reload`.
