from fastapi import FastAPI, HTTPException, Response, status

from app.models import Employee, EmployeeCreate, EmployeeUpdate
from app.store import EmployeeStore

app = FastAPI(
    title="Employee Management API",
    description="A CRUD REST API for managing employees.",
    version="1.0.0",
)

store = EmployeeStore()


@app.post(
    "/employees",
    response_model=Employee,
    status_code=status.HTTP_201_CREATED,
    summary="Add an employee",
)
def create_employee(employee: EmployeeCreate) -> Employee:
    return store.create(employee)


@app.get("/employees", response_model=list[Employee], summary="List all employees")
def list_employees() -> list[Employee]:
    return store.list()


@app.get(
    "/employees/{employee_id}",
    response_model=Employee,
    summary="Retrieve employee details",
)
def get_employee(employee_id: int) -> Employee:
    employee = store.get(employee_id)
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found"
        )
    return employee


@app.patch(
    "/employees/{employee_id}",
    response_model=Employee,
    summary="Update employee information",
)
def update_employee(employee_id: int, data: EmployeeUpdate) -> Employee:
    employee = store.update(employee_id, data)
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found"
        )
    return employee


@app.delete(
    "/employees/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an employee",
)
def delete_employee(employee_id: int) -> Response:
    if not store.delete(employee_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found"
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
