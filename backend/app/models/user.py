"""
User Model
Base authentication and authorization model
"""

from beanie import Document
from pydantic import EmailStr, Field
from datetime import datetime
from typing import Optional
from enum import Enum


class UserRole(str, Enum):
    """User roles enum"""
    ADMIN = "admin"
    HR = "hr"
    MANAGER = "manager"
    EMPLOYEE = "employee"
    CANDIDATE = "candidate"


class User(Document):
    """User model for authentication"""
    
    email: EmailStr = Field(..., unique=True, index=True)
    password_hash: str
    role: UserRole
    is_active: bool = True
    is_verified: bool = False
    
    # Profile Information
    first_name: str
    last_name: str
    phone: Optional[str] = None
    profile_picture: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    
    # Reference to specific role document
    employee_id: Optional[str] = None  # Reference to Employee document
    candidate_id: Optional[str] = None  # Reference to Candidate document
    
    class Settings:
        name = "users"
        indexes = [
            "email",
            "role",
            "is_active"
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            datetime: lambda dt: dt.isoformat() if dt else None
        }
    
    @property
    def full_name(self) -> str:
        """Get full name"""
        return f"{self.first_name} {self.last_name}"
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@fwc.com",
                "first_name": "John",
                "last_name": "Doe",
                "role": "employee",
                "phone": "+1234567890"
            }
        }
