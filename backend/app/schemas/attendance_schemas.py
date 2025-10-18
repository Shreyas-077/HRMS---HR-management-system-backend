"""
Attendance model Pydantic schemas for request/response validation
"""

from typing import Optional, Dict
from datetime import datetime, time
from datetime import date as date_type
from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal

from app.models.attendance import AttendanceStatus


class AttendanceBase(BaseModel):
    """Base attendance schema"""
    date: date_type = Field(..., description="Attendance date")
    status: AttendanceStatus = Field(..., description="Attendance status")


class AttendanceCheckIn(BaseModel):
    """Schema for check-in"""
    employee_id: str = Field(..., description="Employee ID")
    check_in_time: Optional[datetime] = Field(None, description="Check-in time (defaults to now)")
    location: Optional[str] = Field(None, max_length=200, description="Check-in location")
    notes: Optional[str] = Field(None, max_length=500)


class AttendanceCheckOut(BaseModel):
    """Schema for check-out"""
    check_out_time: Optional[datetime] = Field(None, description="Check-out time (defaults to now)")
    location: Optional[str] = Field(None, max_length=200, description="Check-out location")
    notes: Optional[str] = Field(None, max_length=500)


class AttendanceCreate(AttendanceBase):
    """Schema for creating attendance record"""
    employee_id: str = Field(..., description="Employee ID")
    check_in_time: Optional[datetime] = None
    check_out_time: Optional[datetime] = None
    total_hours: Optional[Decimal] = Field(None, ge=0, le=24)
    is_late: Optional[bool] = Field(default=False)
    location: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = Field(None, max_length=500)


class AttendanceUpdate(BaseModel):
    """Schema for updating attendance"""
    status: Optional[AttendanceStatus] = None
    check_in_time: Optional[time] = None
    check_out_time: Optional[time] = None
    total_hours: Optional[Decimal] = Field(None, ge=0, le=24)
    is_late: Optional[bool] = None
    location: Optional[str] = Field(None, max_length=200)
    notes: Optional[str] = Field(None, max_length=500)
    approved_by: Optional[str] = None


class AttendanceResponse(AttendanceBase):
    """Schema for attendance response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Attendance record ID")
    employee_id: str = Field(..., description="Employee ID")
    employee_name: Optional[str] = Field(None, description="Employee full name")
    check_in_time: Optional[time] = None
    check_out_time: Optional[time] = None
    total_hours: Optional[Decimal] = None
    is_late: bool = Field(default=False)
    location: Optional[str] = None
    notes: Optional[str] = None
    approved_by: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

class AttendanceListResponse(BaseModel):
    """Schema for attendance list item"""
    id: str
    employee_id: str
    employee_name: Optional[str] = None
    date: date_type
    status: AttendanceStatus
    check_in_time: Optional[time] = None
    check_out_time: Optional[time] = None
    total_hours: Optional[Decimal] = None
    is_late: bool


class AttendanceFilter(BaseModel):
    """Schema for attendance filters"""
    employee_id: Optional[str] = None
    start_date: Optional[date_type] = None
    end_date: Optional[date_type] = None
    status: Optional[AttendanceStatus] = None
    is_late: Optional[bool] = None


class AttendanceSummary(BaseModel):
    """Schema for attendance summary"""
    employee_id: str
    employee_name: Optional[str] = None
    period: str = Field(..., description="Summary period (e.g., 'January 2024')")
    total_days: int = Field(default=0)
    present_days: int = Field(default=0)
    absent_days: int = Field(default=0)
    half_days: int = Field(default=0)
    leaves: int = Field(default=0)
    holidays: int = Field(default=0)
    late_arrivals: int = Field(default=0)
    total_hours: Decimal = Field(default=Decimal("0.0"))
    average_hours_per_day: Decimal = Field(default=Decimal("0.0"))
    attendance_percentage: Decimal = Field(default=Decimal("0.0"))


class MonthlyAttendanceRequest(BaseModel):
    """Schema for requesting monthly attendance"""
    employee_id: str = Field(..., description="Employee ID")
    month: int = Field(..., ge=1, le=12, description="Month (1-12)")
    year: int = Field(..., ge=2000, le=2100, description="Year")


class BulkAttendanceCreate(BaseModel):
    """Schema for bulk attendance creation"""
    date: date_type = Field(..., description="Attendance date")
    records: list[AttendanceCreate] = Field(..., min_length=1, description="List of attendance records")


class AttendanceStatistics(BaseModel):
    """Attendance statistics"""
    total_present: int = Field(default=0)
    total_absent: int = Field(default=0)
    total_on_leave: int = Field(default=0)
    total_late: int = Field(default=0)
    attendance_rate: Decimal = Field(default=Decimal("0.0"))
    by_department: Dict[str, Dict[str, int]] = Field(default_factory=dict)
