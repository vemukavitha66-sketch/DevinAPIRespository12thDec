"""End-to-end CRUD tests for the Employee Management API.

Covers create, read (single + list), partial update, and delete against a
live server, including 404 handling for missing resources.

Note: ``reset_data`` empties the store before each test but does not reset
the id counter, so ids continue incrementing across tests. Tests therefore
assert relative id relationships rather than absolute values.
"""

from typing import Any

import pytest
from playwright.sync_api import APIRequestContext

DEFAULT_EMPLOYEE: dict[str, Any] = {
    "name": "Ada Lovelace",
    "email": "ada@example.com",
    "department": "Engineering",
    "role": "Software Engineer",
    "salary": 75000.0,
}

# Far beyond any id the auto-incrementing counter will reach in a test run.
MISSING_ID = 999_999_999


def create_employee(api: APIRequestContext, **overrides: Any) -> dict[str, Any]:
    """Create an employee via POST /employees and return the response body.

    Uses ``DEFAULT_EMPLOYEE`` as the base payload; any keyword argument
    overrides the matching field. Asserts the request succeeds with 201.
    """
    payload = {**DEFAULT_EMPLOYEE, **overrides}
    response = api.post("/employees", data=payload)
    assert response.status == 201, (
        f"POST /employees failed: {response.status} {response.body()!r}"
    )
    return response.json()


def test_create_employee_returns_201_full_body_and_integer_id(
    api: APIRequestContext,
) -> None:
    response = api.post("/employees", data=DEFAULT_EMPLOYEE)

    assert response.status == 201
    body = response.json()
    assert set(body) == {
        "id",
        "name",
        "email",
        "department",
        "role",
        "salary",
    }
    assert isinstance(body["id"], int)
    for field, value in DEFAULT_EMPLOYEE.items():
        assert body[field] == value


def test_create_employee_strips_whitespace(api: APIRequestContext) -> None:
    body = create_employee(
        api,
        name="  Grace Hopper  ",
        department="  Engineering  ",
        role="  Admiral  ",
    )

    assert body["name"] == "Grace Hopper"
    assert body["department"] == "Engineering"
    assert body["role"] == "Admiral"


def test_created_employee_ids_increment_sequentially(
    api: APIRequestContext,
) -> None:
    first = create_employee(api)
    second = create_employee(api)
    third = create_employee(api)

    assert second["id"] == first["id"] + 1
    assert third["id"] == second["id"] + 1


def test_get_employee_by_id_returns_created_employee(
    api: APIRequestContext,
) -> None:
    created = create_employee(api, name="Alan Turing")

    response = api.get(f"/employees/{created['id']}")

    assert response.status == 200
    assert response.json() == created


def test_get_missing_employee_returns_404(api: APIRequestContext) -> None:
    response = api.get(f"/employees/{MISSING_ID}")

    assert response.status == 404
    assert response.json() == {"detail": "Employee not found"}


def test_list_employees_returns_all_created(api: APIRequestContext) -> None:
    created = [
        create_employee(api, name="Employee One"),
        create_employee(api, name="Employee Two"),
        create_employee(api, name="Employee Three"),
    ]

    response = api.get("/employees")

    assert response.status == 200
    body = response.json()
    assert len(body) == len(created)
    assert sorted(body, key=lambda e: e["id"]) == sorted(
        created, key=lambda e: e["id"]
    )


def test_list_employees_empty_store_returns_empty_list(
    api: APIRequestContext,
) -> None:
    response = api.get("/employees")

    assert response.status == 200
    assert response.json() == []


def test_patch_employee_updates_only_sent_fields(
    api: APIRequestContext,
) -> None:
    created = create_employee(api)

    response = api.patch(
        f"/employees/{created['id']}",
        data={"name": "Renamed Person", "salary": 99000.0},
    )

    assert response.status == 200
    body = response.json()
    assert body["name"] == "Renamed Person"
    assert body["salary"] == 99000.0
    # Unsent fields are preserved.
    for field in ("id", "email", "department", "role"):
        assert body[field] == created[field]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "Katherine Johnson"),
        ("email", "katherine@example.com"),
        ("department", "Mathematics"),
        ("role", "Aerospace Mathematician"),
        ("salary", 12345.67),
    ],
)
def test_patch_employee_updates_each_field(
    api: APIRequestContext, field: str, value: Any
) -> None:
    created = create_employee(api)
    assert created[field] != value

    response = api.patch(
        f"/employees/{created['id']}", data={field: value}
    )

    assert response.status == 200
    body = response.json()
    assert body[field] == value
    # All other fields, including id, are preserved.
    for other_field in created:
        if other_field != field:
            assert body[other_field] == created[other_field]


def test_patch_missing_employee_returns_404(api: APIRequestContext) -> None:
    response = api.patch(
        f"/employees/{MISSING_ID}", data={"name": "Nobody"}
    )

    assert response.status == 404
    assert response.json() == {"detail": "Employee not found"}


def test_delete_employee_returns_204_and_removes_employee(
    api: APIRequestContext,
) -> None:
    created = create_employee(api)

    response = api.delete(f"/employees/{created['id']}")

    assert response.status == 204
    assert response.body() == b""

    get_response = api.get(f"/employees/{created['id']}")
    assert get_response.status == 404
    assert get_response.json() == {"detail": "Employee not found"}


def test_delete_missing_employee_returns_404(api: APIRequestContext) -> None:
    response = api.delete(f"/employees/{MISSING_ID}")

    assert response.status == 404
    assert response.json() == {"detail": "Employee not found"}


def test_delete_same_employee_twice_returns_404(
    api: APIRequestContext,
) -> None:
    created = create_employee(api)

    first_delete = api.delete(f"/employees/{created['id']}")
    assert first_delete.status == 204

    second_delete = api.delete(f"/employees/{created['id']}")
    assert second_delete.status == 404
    assert second_delete.json() == {"detail": "Employee not found"}
