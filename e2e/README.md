# Playwright E2E API Tests

End-to-end API tests for the FastAPI employee-management app in this
repository, built on
[Playwright's API testing](https://playwright.dev/python/docs/api-testing)
(`APIRequestContext`) and pytest. The suite resolves the repo root relative
to `conftest.py`, so it works wherever the repository is checked out.

The test suite launches the app under test as a `uvicorn` subprocess on a
dedicated port, waits for it to become ready, and clears the in-memory
employee store before each test.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Running the tests

```bash
.venv/bin/python -m pytest -v
```

The app under test is started automatically on port `8123`. To use a
different port:

```bash
E2E_API_PORT=9000 .venv/bin/python -m pytest -v
```

## No browser install needed

These tests only exercise the REST API via `playwright.request`, so you do
**not** need to run `playwright install` — no browser binaries are required.

## Project layout

- `conftest.py` — session fixture that launches/tears down the API
  subprocess, an autouse function fixture that resets the employee store,
  and the `api` fixture exposing an `APIRequestContext`.
- `tests/` — the test modules (`test_smoke.py`, etc.).
