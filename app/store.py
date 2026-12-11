import threading
from typing import Optional

from app.models import Employee, EmployeeCreate, EmployeeUpdate


class EmployeeStore:
    """Thread-safe in-memory employee store."""

    def __init__(self) -> None:
        self._employees: dict[int, Employee] = {}
        self._next_id = 1
        self._lock = threading.Lock()

    def create(self, data: EmployeeCreate) -> Employee:
        with self._lock:
            employee = Employee(id=self._next_id, **data.model_dump())
            self._employees[employee.id] = employee
            self._next_id += 1
            return employee

    def get(self, employee_id: int) -> Optional[Employee]:
        with self._lock:
            return self._employees.get(employee_id)

    def list(self) -> list[Employee]:
        with self._lock:
            return list(self._employees.values())

    def update(self, employee_id: int, data: EmployeeUpdate) -> Optional[Employee]:
        with self._lock:
            employee = self._employees.get(employee_id)
            if employee is None:
                return None
            updated = employee.model_copy(
                update=data.model_dump(exclude_unset=True)
            )
            self._employees[employee_id] = updated
            return updated

    def delete(self, employee_id: int) -> bool:
        with self._lock:
            return self._employees.pop(employee_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._employees.clear()
            self._next_id = 1
