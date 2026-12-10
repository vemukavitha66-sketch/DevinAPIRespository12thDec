from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EmployeeBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, examples=["Ada Lovelace"])
    email: EmailStr = Field(..., examples=["ada@example.com"])
    department: str = Field(..., min_length=1, max_length=100, examples=["Engineering"])
    role: str = Field(..., min_length=1, max_length=100, examples=["Software Engineer"])
    salary: float = Field(..., gt=0, examples=[75000.0])


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    department: Optional[str] = Field(None, min_length=1, max_length=100)
    role: Optional[str] = Field(None, min_length=1, max_length=100)
    salary: Optional[float] = Field(None, gt=0)


class Employee(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
