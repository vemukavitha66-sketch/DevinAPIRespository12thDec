"""Smoke test verifying the API is reachable and returns employee data."""

from playwright.sync_api import APIRequestContext


def test_get_employees_returns_200_and_json_list(api: APIRequestContext) -> None:
    response = api.get("/employees")

    assert response.status == 200
    body = response.json()
    assert isinstance(body, list)
