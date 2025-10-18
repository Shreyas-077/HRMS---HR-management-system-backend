"""
Employee model Pydantic schemas for request/response validation
"""

from typing import Optional, List, Dict
from datetime import datetime, date
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from decimal import Decimal

from app.models.employee import EmploymentStatus, EmploymentType


class EmergencyContactSchema(BaseModel):
    """Emergency contact information"""
    name: str = Field(..., min_length=1, max_length=100)
    relationship: str = Field(..., min_length=1, max_length=50)
    phone: str = Field(..., pattern=r"^\+?[1-9]\d{1,14}$")
    email: Optional[EmailStr] = None


class BankDetailsSchema(BaseModel):
    """Bank account details"""
    bank_name: str = Field(..., min_length=1, max_length=100)
    account_number: str = Field(..., min_length=1, max_length=50)
    ifsc_code: Optional[str] = Field(None, max_length=20)
    branch: Optional[str] = Field(None, max_length=100)


class EmployeeBase(BaseModel):
    """Base employee schema"""
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    email: EmailStr = Field(..., description="Official email")
    phone: str = Field(..., pattern=r"^\+?[1-9]\d{1,14}$")
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(None, pattern="^(male|female|other)$")
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)


class EmployeeCreate(EmployeeBase):
    """Schema for creating a new employee"""
    user_id: str = Field(..., description="Reference to User ID")
    employee_id: str = Field(..., min_length=1, max_length=50, description="Unique employee ID")
    department: str = Field(..., min_length=1, max_length=100)
    designation: str = Field(..., min_length=1, max_length=100)
    employment_type: EmploymentType = Field(...)
    date_of_joining: date = Field(...)
    manager_id: Optional[str] = Field(None, description="Manager's employee ID")
    salary: Decimal = Field(..., gt=0, description="Monthly salary")
    emergency_contacts: Optional[List[EmergencyContactSchema]] = None
    bank_details: Optional[BankDetailsSchema] = None


class EmployeeUpdate(BaseModel):
    """Schema for updating employee information"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=50)
    last_name: Optional[str] = Field(None, min_length=1, max_length=50)
    phone: Optional[str] = Field(None, pattern=r"^\+?[1-9]\d{1,14}$")
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(None, pattern="^(male|female|other)$")
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, min_length=1, max_length=100)
    designation: Optional[str] = Field(None, min_length=1, max_length=100)
    employment_type: Optional[EmploymentType] = None
    employment_status: Optional[EmploymentStatus] = None
    manager_id: Optional[str] = None
    salary: Optional[Decimal] = Field(None, gt=0)
    emergency_contacts: Optional[List[EmergencyContactSchema]] = None
    bank_details: Optional[BankDetailsSchema] = None
    profile_picture: Optional[str] = None


class EmployeeResponse(EmployeeBase):
    """Schema for employee response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Employee document ID")
    employee_id: str = Field(..., description="Unique employee ID")
    department: str
    designation: str
    employment_type: EmploymentType
    employment_status: EmploymentStatus
    date_of_joining: date
    date_of_leaving: Optional[date] = None
    manager_id: Optional[str] = None
    manager_name: Optional[str] = Field(None, description="Manager full name")
    salary: Decimal
    emergency_contacts: Optional[List[EmergencyContactSchema]] = None
    bank_details: Optional[BankDetailsSchema] = None
    profile_picture: Optional[str] = None
    documents: Optional[List[str]] = Field(None, description="Document file IDs")
    created_at: datetime
    updated_at: Optional[datetime] = None


class EmployeeListResponse(BaseModel):
    """Schema for employee list item (simplified)"""
    id: str
    employee_id: str
    first_name: str
    last_name: str
    email: EmailStr
    department: str
    designation: str
    employment_type: EmploymentType
    employment_status: EmploymentStatus
    date_of_joining: date
    manager_name: Optional[str] = None


class EmployeeSearchFilter(BaseModel):
    """Schema for employee search filters"""
    department: Optional[str] = None
    designation: Optional[str] = None
    employment_type: Optional[EmploymentType] = None
    employment_status: Optional[EmploymentStatus] = None
    manager_id: Optional[str] = None
    search_query: Optional[str] = Field(None, description="Search in name, email, employee_id")


class EmployeeStatistics(BaseModel):
    """Employee statistics"""
    total_employees: int = Field(default=0)
    active_employees: int = Field(default=0)
    inactive_employees: int = Field(default=0)
    on_leave: int = Field(default=0)
    by_department: Dict[str, int] = Field(default_factory=dict)
    by_employment_type: Dict[str, int] = Field(default_factory=dict)
    new_joiners_this_month: int = Field(default=0)
