"""
Employee Model
Employee information and details
"""

from beanie import Document
from pydantic import EmailStr, Field, ConfigDict
from datetime import datetime, date
from typing import Optional, List
from enum import Enum
from bson import encode


class EmploymentStatus(str, Enum):
    """Employment status enum"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    TERMINATED = "terminated"


class EmploymentType(str, Enum):
    """Employment type enum"""
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERN = "intern"


class Employee(Document):
    """Employee model"""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "employee_code": "EMP001",
                "first_name": "John",
                "last_name": "Doe",
                "email": "john.doe@fwc.com",
                "phone": "+1234567890",
                "department": "Engineering",
                "designation": "Software Engineer",
                "date_of_joining": "2024-01-01",
                "base_salary": 75000
            }
        }
    )
    
    class Settings:
        name = "employees"
        indexes = [
            "user_id",
            "employee_code",
            "email",
            "department",
            "employment_status",
            "manager_id"
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            date: lambda v: datetime.combine(v, datetime.min.time()) if v else None
        }
    
    # Personal Information
    user_id: str = Field(..., index=True)  # Reference to User
    employee_code: str = Field(..., unique=True, index=True)
    first_name: str
    last_name: str
    email: EmailStr = Field(..., unique=True)
    phone: str
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    
    # Employment Details
    department: str
    designation: str
    employment_type: EmploymentType = EmploymentType.FULL_TIME
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE
    date_of_joining: date
    date_of_leaving: Optional[date] = None
    
    # Reporting Structure
    manager_id: Optional[str] = None  # Reference to another Employee
    reporting_to: Optional[str] = None  # Manager name
    
    # Compensation
    base_salary: float
    currency: str = "USD"
    bank_account_number: Optional[str] = None
    bank_name: Optional[str] = None
    bank_ifsc: Optional[str] = None
    
    # Work Information
    work_location: Optional[str] = None
    work_email: Optional[EmailStr] = None
    work_phone: Optional[str] = None
    employee_skills: Optional[List[str]] = []
    
    # Documents
    resume_url: Optional[str] = None
    id_proof_url: Optional[str] = None
    qualification_docs: Optional[List[str]] = []
    
    # Emergency Contact
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    emergency_contact_relation: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
