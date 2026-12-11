"""Validation and error-handling tests for the Employee Management API.

Covers request-body validation on POST /employees and
PATCH /employees/{id} (missing/blank/over-length strings, invalid
emails, non-positive or non-numeric salaries), whitespace trimming,
and routing-level errors (404 unknown route/id, 405 wrong method,
422 non-integer path ids and malformed JSON bodies).
"""

from typing import Any

import pytest
from playwright.sync_api import APIRequestContext

VALID_EMPLOYEE: dict = {
    "name": "Ada Lovelace",
    "email": "ada@example.com",
    "department": "Engineering",
    "role": "Software Engineer",
    "salary": 75000.0,
}

REQUIRED_FIELDS = ["name", "email", "department", "role", "salary"]
STRING_FIELDS = ["name", "department", "role"]


def _create_employee(api: APIRequestContext, **overrides: Any) -> dict:
    """POST a valid employee (with optional field overrides); return the body."""
    response = api.post("/employees", data={**VALID_EMPLOYEE, **overrides})
    assert response.status == 201, f"setup POST failed: {response.text()}"
    return response.json()


def _error_fields(response) -> list:
    """Return the offending field name from each item in a 422 detail list."""
    detail = response.json()["detail"]
    assert isinstance(detail, list)
    return [error["loc"][-1] for error in detail]


# --- POST /employees: required fields -------------------------------------


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_post_missing_required_field_returns_422(
    api: APIRequestContext, field: str
) -> None:
    payload = {key: value for key, value in VALID_EMPLOYEE.items() if key != field}

    response = api.post("/employees", data=payload)

    assert response.status == 422
    assert field in _error_fields(response)


def test_post_empty_body_returns_422(api: APIRequestContext) -> None:
    response = api.post("/employees", data={})

    assert response.status == 422
    for field in REQUIRED_FIELDS:
        assert field in _error_fields(response)


# --- POST /employees: string field constraints ----------------------------


@pytest.mark.parametrize("field", STRING_FIELDS)
@pytest.mark.parametrize("value", ["", "   ", "\t\n"])
def test_post_blank_or_whitespace_string_returns_422(
    api: APIRequestContext, field: str, value: str
) -> None:
    response = api.post("/employees", data={**VALID_EMPLOYEE, field: value})

    assert response.status == 422
    assert field in _error_fields(response)


@pytest.mark.parametrize("field", STRING_FIELDS)
def test_post_string_over_100_chars_returns_422(
    api: APIRequestContext, field: str
) -> None:
    response = api.post("/employees", data={**VALID_EMPLOYEE, field: "x" * 101})

    assert response.status == 422
    assert field in _error_fields(response)


@pytest.mark.parametrize("field", STRING_FIELDS)
def test_post_string_exactly_100_chars_succeeds(
    api: APIRequestContext, field: str
) -> None:
    response = api.post("/employees", data={**VALID_EMPLOYEE, field: "x" * 100})

    assert response.status == 201
    assert response.json()[field] == "x" * 100


def test_post_strips_surrounding_whitespace(api: APIRequestContext) -> None:
    response = api.post(
        "/employees",
        data={
            **VALID_EMPLOYEE,
            "name": "  Ada Lovelace  ",
            "department": "\tEngineering\n",
        },
    )

    assert response.status == 201
    body = response.json()
    assert body["name"] == "Ada Lovelace"
    assert body["department"] == "Engineering"


# --- POST /employees: email and salary -------------------------------------


@pytest.mark.parametrize(
    "email",
    ["not-an-email", "missing@tld", "@example.com",
     "spaces in@email.com", "a@@b.com", ""],
)
def test_post_invalid_email_returns_422(
    api: APIRequestContext, email: str
) -> None:
    response = api.post("/employees", data={**VALID_EMPLOYEE, "email": email})

    assert response.status == 422
    assert "email" in _error_fields(response)


@pytest.mark.parametrize("salary", [0, -1, -0.01, "abc"])
def test_post_invalid_salary_returns_422(
    api: APIRequestContext, salary: Any
) -> None:
    response = api.post("/employees", data={**VALID_EMPLOYEE, "salary": salary})

    assert response.status == 422
    assert "salary" in _error_fields(response)


def test_post_numeric_string_salary_is_coerced(api: APIRequestContext) -> None:
    response = api.post("/employees", data={**VALID_EMPLOYEE, "salary": "1234.5"})

    assert response.status == 201
    assert response.json()["salary"] == 1234.5


def test_post_ignores_extra_fields(api: APIRequestContext) -> None:
    response = api.post(
        "/employees",
        data={**VALID_EMPLOYEE, "nickname": "ada", "level": 9},
    )

    assert response.status == 201
    body = response.json()
    assert "nickname" not in body
    assert "level" not in body


# --- PATCH /employees/{id} ------------------------------------------------


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", "   "),
        ("name", "x" * 101),
        ("department", ""),
        ("department", "x" * 101),
        ("role", ""),
        ("role", "x" * 101),
        ("email", "not-an-email"),
        ("salary", 0),
        ("salary", -5000),
        ("salary", "abc"),
    ],
)
def test_patch_invalid_field_value_returns_422(
    api: APIRequestContext, field: str, value: Any
) -> None:
    employee = _create_employee(api)

    response = api.patch(f"/employees/{employee['id']}", data={field: value})

    assert response.status == 422
    assert field in _error_fields(response)


def test_patch_empty_body_returns_200_and_is_noop(api: APIRequestContext) -> None:
    employee = _create_employee(api)

    response = api.patch(f"/employees/{employee['id']}", data={})

    assert response.status == 200
    assert response.json() == employee


def test_patch_strips_surrounding_whitespace(api: APIRequestContext) -> None:
    employee = _create_employee(api)

    response = api.patch(
        f"/employees/{employee['id']}", data={"name": "  Grace Hopper  "}
    )

    assert response.status == 200
    assert response.json()["name"] == "Grace Hopper"


def test_patch_nonexistent_employee_returns_404(api: APIRequestContext) -> None:
    response = api.patch("/employees/9999", data={"name": "Nobody"})

    assert response.status == 404


# --- Routing / method / payload errors ------------------------------------


def test_get_unknown_route_returns_404(api: APIRequestContext) -> None:
    response = api.get("/nonexistent")

    assert response.status == 404


def test_get_nonexistent_employee_returns_404(api: APIRequestContext) -> None:
    response = api.get("/employees/9999")

    assert response.status == 404


def test_post_to_employee_id_path_returns_405(api: APIRequestContext) -> None:
    response = api.post("/employees/1", data=VALID_EMPLOYEE)

    assert response.status == 405


def test_put_to_employees_collection_returns_405(api: APIRequestContext) -> None:
    response = api.put("/employees", data=VALID_EMPLOYEE)

    assert response.status == 405


def test_get_non_integer_employee_id_returns_422(api: APIRequestContext) -> None:
    response = api.get("/employees/abc")

    assert response.status == 422


def test_patch_non_integer_employee_id_returns_422(api: APIRequestContext) -> None:
    response = api.patch("/employees/abc", data={"name": "Nobody"})

    assert response.status == 422


def test_post_malformed_json_body_returns_422(api: APIRequestContext) -> None:
    # data must be bytes: a str is JSON-encoded by Playwright, which would
    # arrive as a valid JSON string rather than a malformed document.
    response = api.post(
        "/employees",
        data=b"{not valid json",
        headers={"Content-Type": "application/json"},
    )

    assert response.status == 422
    detail = response.json()["detail"]
    assert isinstance(detail, list)
    assert detail[0]["type"] == "json_invalid"
