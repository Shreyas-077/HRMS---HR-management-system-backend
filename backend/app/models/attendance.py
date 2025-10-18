"""
Attendance Model
Employee attendance tracking
"""

from beanie import Document
from pydantic import Field, ConfigDict, field_validator
from datetime import datetime, time
from datetime import date as date_type
from typing import Optional
from enum import Enum


class AttendanceStatus(str, Enum):
    """Attendance status enum"""
    PRESENT = "present"
    ABSENT = "absent"
    HALF_DAY = "half_day"
    LEAVE = "leave"
    HOLIDAY = "holiday"
    WEEKEND = "weekend"


class Attendance(Document):
    """Attendance model"""
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "employee_id": "507f1f77bcf86cd799439011",
                "employee_name": "John Doe",
                "date": "2024-01-15",
                "check_in_time": "09:00:00",
                "check_out_time": "18:00:00",
                "total_hours": 9.0,
                "status": "present"
            }
        }
    )
    
    employee_id: str = Field(..., index=True)
    employee_name: str
    date: date_type = Field(..., index=True)
    
    # Time tracking
    check_in_time: Optional[time] = None
    check_out_time: Optional[time] = None
    total_hours: Optional[float] = 0.0
    
    # Status
    status: AttendanceStatus = AttendanceStatus.PRESENT
    is_late: bool = False
    late_by_minutes: Optional[int] = 0
    
    # Location (optional)
    check_in_location: Optional[str] = None
    check_out_location: Optional[str] = None
    
    # Notes
    remarks: Optional[str] = None
    approved_by: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    @field_validator('check_in_time', 'check_out_time', mode='before')
    @classmethod
    def convert_datetime_to_time(cls, v):
        """Convert datetime objects to time objects when reading from DB"""
        if v is None:
            return None
        if isinstance(v, datetime):
            return v.time()
        if isinstance(v, time):
            return v
        return v
    
    class Settings:
        name = "attendance"
        indexes = [
            "employee_id",
            "date",
            "status",
            [("employee_id", 1), ("date", -1)]  # Compound index
        ]
        # Use Beanie's bson_encoders for date and time serialization
        bson_encoders = {
            date_type: lambda v: datetime.combine(v, datetime.min.time()) if v else None,
            time: lambda v: datetime.combine(datetime.min, v) if v else None
        }
