# e2e-ts — Playwright TypeScript API E2E Tests

End-to-end API tests for the FastAPI Employee Management app in the parent
repository, written in TypeScript with [Playwright Test](https://playwright.dev)
using its built-in `request` API-testing fixture (no browser involved).

## Prerequisites

- Node.js 18+ and npm
- The Python venv at `../.venv` with FastAPI/uvicorn installed (it already is
  in this repo). Playwright launches the API automatically via `webServer` in
  `playwright.config.ts` — no need to start it manually.

## Setup

```bash
npm install
```

Note: `npx playwright install` is **not** needed — these are API tests and do
not download or launch any browsers.

## Run

```bash
npm test            # playwright test
npx playwright test # equivalent
```

Other useful commands:

```bash
npm run test:headed # playwright test --headed
npm run typecheck   # tsc --noEmit
```

## Configuration

- Base URL defaults to `http://localhost:8123`.
- Set `E2E_API_PORT` to override the port (used for both `baseURL` and the
  uvicorn server launched by `webServer`):

  ```bash
  E2E_API_PORT=9000 npx playwright test
  ```

- `webServer` runs
  `../.venv/bin/python -m uvicorn app.main:app --port <PORT>` from the repo
  root and waits for `http://localhost:<PORT>/docs` to respond.
- `reuseExistingServer` is enabled locally (a server already running on the
  port is reused) and disabled on CI (`process.env.CI` set).

## Tests

- `tests/employees.spec.ts` — smoke spec: `GET /employees` returns 200 and an
  array; plus a create-then-list round trip.
- `tests/helpers.ts` — `resetEmployeeStore()` clears the in-memory store
  before each test (`GET /employees`, then `DELETE /employees/{id}` for each
  entry) since the API has no bulk-clear endpoint.
