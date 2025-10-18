"""
Payroll Model
Employee salary and payroll management
"""

from beanie import Document
from pydantic import Field
from datetime import datetime, date
from typing import Optional, Dict
from enum import Enum


class PayrollStatus(str, Enum):
    """Payroll status enum"""
    DRAFT = "draft"
    PROCESSED = "processed"
    PAID = "paid"
    ON_HOLD = "on_hold"


class Payroll(Document):
    """Payroll model"""
    
    employee_id: str = Field(..., index=True)
    employee_name: str
    employee_code: str
    
    # Period
    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2020, le=2100)
    pay_period_start: date
    pay_period_end: date
    
    # Salary Components
    base_salary: float
    
    # Earnings
    basic_pay: float
    hra: float = 0.0  # House Rent Allowance
    transport_allowance: float = 0.0
    medical_allowance: float = 0.0
    special_allowance: float = 0.0
    bonus: float = 0.0
    overtime_pay: float = 0.0
    other_earnings: Dict[str, float] = {}
    
    # Deductions
    pf: float = 0.0  # Provident Fund
    esi: float = 0.0  # Employee State Insurance
    professional_tax: float = 0.0
    income_tax: float = 0.0
    loan_deduction: float = 0.0
    other_deductions: Dict[str, float] = {}
    
    # Calculated fields
    total_earnings: float = 0.0
    total_deductions: float = 0.0
    net_salary: float = 0.0
    
    # Attendance impact
    working_days: int = 0
    present_days: int = 0
    absent_days: int = 0
    leave_days: int = 0
    
    # Payment details
    status: PayrollStatus = PayrollStatus.DRAFT
    payment_date: Optional[date] = None
    payment_method: Optional[str] = None  # bank_transfer, cash, cheque
    transaction_id: Optional[str] = None
    
    # Notes
    remarks: Optional[str] = None
    processed_by: Optional[str] = None
    approved_by: Optional[str] = None
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "payroll"
        indexes = [
            "employee_id",
            "status",
            [("employee_id", 1), ("year", -1), ("month", -1)]  # Compound index
        ]
        # Use Beanie's bson_encoders for date serialization
        bson_encoders = {
            date: lambda v: datetime.combine(v, datetime.min.time()) if v else None
        }
    
    def calculate_totals(self):
        """Calculate total earnings, deductions, and net salary"""
        self.total_earnings = (
            self.basic_pay + self.hra + self.transport_allowance +
            self.medical_allowance + self.special_allowance + self.bonus +
            self.overtime_pay + sum(self.other_earnings.values())
        )
        
        self.total_deductions = (
            self.pf + self.esi + self.professional_tax + self.income_tax +
            self.loan_deduction + sum(self.other_deductions.values())
        )
        
        self.net_salary = self.total_earnings - self.total_deductions
    
    class Config:
        json_schema_extra = {
            "example": {
                "employee_id": "507f1f77bcf86cd799439011",
                "employee_name": "John Doe",
                "employee_code": "EMP001",
                "month": 1,
                "year": 2024,
                "base_salary": 75000,
                "basic_pay": 45000,
                "hra": 20000,
                "transport_allowance": 2000,
                "pf": 5400,
                "income_tax": 10000,
                "status": "processed"
            }
        }
