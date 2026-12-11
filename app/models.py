from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

NonBlankStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class EmployeeBase(BaseModel):
    name: NonBlankStr = Field(examples=["Ada Lovelace"])
    email: EmailStr = Field(examples=["ada@example.com"])
    department: NonBlankStr = Field(examples=["Engineering"])
    role: NonBlankStr = Field(examples=["Software Engineer"])
    salary: float = Field(gt=0, examples=[75000.0])


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    name: Optional[NonBlankStr] = None
    email: Optional[EmailStr] = None
    department: Optional[NonBlankStr] = None
    role: Optional[NonBlankStr] = None
    salary: Optional[float] = Field(None, gt=0)


class Employee(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
