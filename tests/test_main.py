import pytest
from fastapi.testclient import TestClient

from app.main import app, store


@pytest.fixture()
def client():
    store.clear()
    return TestClient(app)


def sample_employee(**overrides):
    data = {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "department": "Engineering",
        "role": "Software Engineer",
        "salary": 75000.0,
    }
    data.update(overrides)
    return data


def create(client, **overrides):
    return client.post("/employees", json=sample_employee(**overrides))


def test_create_employee_returns_201_and_body(client):
    response = create(client)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["name"] == "Ada Lovelace"
    assert body["email"] == "ada@example.com"
    assert body["department"] == "Engineering"
    assert body["role"] == "Software Engineer"
    assert body["salary"] == 75000.0


def test_create_employee_ids_increment(client):
    first = create(client).json()
    second = create(client, name="Grace Hopper", email="grace@example.com").json()
    assert first["id"] == 1
    assert second["id"] == 2


def test_get_employee(client):
    created = create(client).json()
    response = client.get(f"/employees/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_employee_not_found(client):
    response = client.get("/employees/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found"


def test_list_employees(client):
    create(client)
    create(client, name="Grace Hopper", email="grace@example.com")
    response = client.get("/employees")
    assert response.status_code == 200
    employees = response.json()
    assert len(employees) == 2
    assert {e["name"] for e in employees} == {"Ada Lovelace", "Grace Hopper"}


def test_list_employees_empty(client):
    response = client.get("/employees")
    assert response.status_code == 200
    assert response.json() == []


def test_update_employee(client):
    created = create(client).json()
    response = client.patch(
        f"/employees/{created['id']}",
        json={"role": "Staff Engineer", "salary": 95000.0},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "Staff Engineer"
    assert body["salary"] == 95000.0
    assert body["name"] == "Ada Lovelace"


def test_update_employee_not_found(client):
    response = client.patch("/employees/999", json={"role": "Manager"})
    assert response.status_code == 404


def test_delete_employee(client):
    created = create(client).json()
    response = client.delete(f"/employees/{created['id']}")
    assert response.status_code == 204
    assert client.get(f"/employees/{created['id']}").status_code == 404


def test_delete_employee_not_found(client):
    assert client.delete("/employees/999").status_code == 404


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", "   "),
        ("email", "not-an-email"),
        ("department", ""),
        ("role", ""),
        ("salary", 0),
        ("salary", -100),
    ],
)
def test_create_employee_invalid_fields_rejected(client, field, value):
    response = create(client, **{field: value})
    assert response.status_code == 422


def test_create_employee_missing_field_rejected(client):
    payload = sample_employee()
    del payload["email"]
    response = client.post("/employees", json=payload)
    assert response.status_code == 422


def test_update_employee_invalid_salary_rejected(client):
    created = create(client).json()
    response = client.patch(f"/employees/{created['id']}", json={"salary": -5})
    assert response.status_code == 422


def test_openapi_docs_available(client):
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200
