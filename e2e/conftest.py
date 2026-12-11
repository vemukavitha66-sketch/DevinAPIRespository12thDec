"""Shared pytest fixtures for the Playwright E2E API test suite.

These fixtures start the FastAPI employee-management app as a subprocess,
wait for it to become ready, and expose a Playwright APIRequestContext
bound to its base URL. The app's in-memory store is cleared before every
test by listing and deleting all employees.
"""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Generator, Iterator

import pytest
from playwright.sync_api import APIRequestContext, Playwright

API_REPO_ROOT = Path(__file__).resolve().parent.parent
API_PYTHON = str(API_REPO_ROOT / ".venv" / "bin" / "python")
STARTUP_TIMEOUT_SECONDS = 15.0
POLL_INTERVAL_SECONDS = 0.25


def _wait_for_server(base_url: str, process: subprocess.Popen) -> None:
    """Poll GET /docs until it returns 200 or the timeout elapses."""
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                f"API server exited with code {process.returncode} "
                "before becoming ready."
            )
        try:
            with urllib.request.urlopen(f"{base_url}/docs", timeout=1) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(POLL_INTERVAL_SECONDS)
    raise TimeoutError(
        f"API at {base_url} did not respond with 200 on /docs within "
        f"{STARTUP_TIMEOUT_SECONDS}s."
    )


@pytest.fixture(scope="session")
def base_url() -> Iterator[str]:
    """Launch the FastAPI app as a subprocess and yield its base URL.

    The port is read from E2E_API_PORT (default 8123). The server is
    considered ready once GET /docs returns 200. The subprocess is
    terminated on teardown.
    """
    port = int(os.environ.get("E2E_API_PORT", "8123"))
    process = subprocess.Popen(
        [API_PYTHON, "-m", "uvicorn", "app.main:app", "--port", str(port)],
        cwd=str(API_REPO_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://localhost:{port}"
    try:
        _wait_for_server(url, process)
        yield url
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


@pytest.fixture(autouse=True)
def reset_data(playwright: Playwright, base_url: str) -> Generator[None, None, None]:
    """Clear the in-memory employee store before each test.

    The app has no bulk-clear endpoint, so every employee returned by
    GET /employees is deleted individually.
    """
    context = playwright.request.new_context(base_url=base_url)
    try:
        response = context.get("/employees")
        assert response.ok, f"GET /employees failed: {response.status}"
        for employee in response.json():
            delete_response = context.delete(f"/employees/{employee['id']}")
            assert delete_response.ok, (
                f"DELETE /employees/{employee['id']} failed: "
                f"{delete_response.status}"
            )
    finally:
        context.dispose()
    yield


@pytest.fixture()
def api(playwright: Playwright, base_url: str) -> Iterator[APIRequestContext]:
    """Provide a Playwright APIRequestContext bound to the app base URL."""
    context = playwright.request.new_context(base_url=base_url)
    try:
        yield context
    finally:
        context.dispose()
