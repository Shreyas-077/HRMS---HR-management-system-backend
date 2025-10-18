"""
Payroll model Pydantic schemas for request/response validation
"""

from typing import Optional
from datetime import datetime, date
from pydantic import BaseModel, Field, ConfigDict, field_validator
from decimal import Decimal

from app.models.payroll import PayrollStatus


class PayrollBase(BaseModel):
    """Base payroll schema"""
    employee_id: str = Field(..., description="Employee ID")
    month: int = Field(..., ge=1, le=12, description="Payroll month (1-12)")
    year: int = Field(..., ge=2000, le=2100, description="Payroll year")


class PayrollCreate(PayrollBase):
    """Schema for creating payroll"""
    basic_salary: Decimal = Field(..., gt=0, description="Basic salary")
    hra: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0, description="House Rent Allowance")
    transport_allowance: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    medical_allowance: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    special_allowance: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    other_allowance: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    bonus: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    overtime_pay: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    
    provident_fund: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0, description="PF deduction")
    esi: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0, description="ESI deduction")
    professional_tax: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    income_tax: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0, description="TDS")
    loan_deduction: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    other_deduction: Optional[Decimal] = Field(default=Decimal("0.0"), ge=0)
    
    working_days: int = Field(..., ge=0, le=31, description="Total working days in month")
    present_days: int = Field(..., ge=0, le=31, description="Days present")
    leave_days: Optional[int] = Field(default=0, ge=0, le=31)
    
    notes: Optional[str] = Field(None, max_length=500)


class PayrollUpdate(BaseModel):
    """Schema for updating payroll"""
    status: Optional[PayrollStatus] = None
    basic_salary: Optional[Decimal] = Field(None, gt=0)
    hra: Optional[Decimal] = Field(None, ge=0)
    transport_allowance: Optional[Decimal] = Field(None, ge=0)
    medical_allowance: Optional[Decimal] = Field(None, ge=0)
    special_allowance: Optional[Decimal] = Field(None, ge=0)
    other_allowance: Optional[Decimal] = Field(None, ge=0)
    bonus: Optional[Decimal] = Field(None, ge=0)
    overtime_pay: Optional[Decimal] = Field(None, ge=0)
    
    provident_fund: Optional[Decimal] = Field(None, ge=0)
    esi: Optional[Decimal] = Field(None, ge=0)
    professional_tax: Optional[Decimal] = Field(None, ge=0)
    income_tax: Optional[Decimal] = Field(None, ge=0)
    loan_deduction: Optional[Decimal] = Field(None, ge=0)
    other_deduction: Optional[Decimal] = Field(None, ge=0)
    
    working_days: Optional[int] = Field(None, ge=0, le=31)
    present_days: Optional[int] = Field(None, ge=0, le=31)
    leave_days: Optional[int] = Field(None, ge=0, le=31)
    
    notes: Optional[str] = Field(None, max_length=500)
    processed_by: Optional[str] = None
    processed_at: Optional[datetime] = None
    payment_date: Optional[date] = None


class PayrollResponse(PayrollBase):
    """Schema for payroll response"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Payroll record ID")
    employee_name: Optional[str] = Field(None, description="Employee full name")
    status: PayrollStatus
    
    basic_salary: Decimal
    hra: Decimal
    transport_allowance: Decimal
    medical_allowance: Decimal
    special_allowance: Decimal
    other_allowance: Decimal
    bonus: Decimal
    overtime_pay: Decimal
    gross_salary: Decimal
    
    provident_fund: Decimal
    esi: Decimal
    professional_tax: Decimal
    income_tax: Decimal
    loan_deduction: Decimal
    other_deduction: Decimal
    total_deductions: Decimal
    
    net_salary: Decimal
    
    working_days: int
    present_days: int
    leave_days: int
    
    notes: Optional[str] = None
    processed_by: Optional[str] = None
    processed_at: Optional[datetime] = None
    payment_date: Optional[date] = None
    
    created_at: datetime
    updated_at: Optional[datetime] = None


class PayrollListResponse(BaseModel):
    """Schema for payroll list item"""
    id: str
    employee_id: str
    employee_name: Optional[str] = None
    month: int
    year: int
    status: PayrollStatus
    gross_salary: Decimal
    total_deductions: Decimal
    net_salary: Decimal
    payment_date: Optional[date] = None


class PayrollFilter(BaseModel):
    """Schema for payroll filters"""
    employee_id: Optional[str] = None
    month: Optional[int] = Field(None, ge=1, le=12)
    year: Optional[int] = Field(None, ge=2000, le=2100)
    status: Optional[PayrollStatus] = None


class PayslipResponse(BaseModel):
    """Schema for detailed payslip"""
    payroll: PayrollResponse
    employee_details: dict = Field(..., description="Employee basic info")
    company_details: dict = Field(..., description="Company information")
    payment_breakdown: dict = Field(..., description="Detailed earnings and deductions")


class BulkPayrollProcess(BaseModel):
    """Schema for bulk payroll processing"""
    month: int = Field(..., ge=1, le=12, description="Month to process")
    year: int = Field(..., ge=2000, le=2100, description="Year to process")
    employee_ids: Optional[list[str]] = Field(None, description="Specific employees (None = all active)")
    auto_calculate: bool = Field(default=True, description="Auto-calculate from attendance")


class PayrollCalculationRequest(BaseModel):
    """Schema for payroll calculation request"""
    employee_id: str
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000, le=2100)


class PayrollStatistics(BaseModel):
    """Payroll statistics"""
    total_payrolls: int = Field(default=0)
    total_gross_salary: Decimal = Field(default=Decimal("0.0"))
    total_deductions: Decimal = Field(default=Decimal("0.0"))
    total_net_salary: Decimal = Field(default=Decimal("0.0"))
    processed_count: int = Field(default=0)
    paid_count: int = Field(default=0)
    pending_count: int = Field(default=0)
