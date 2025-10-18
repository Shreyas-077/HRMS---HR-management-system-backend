"""
Payroll Controller
Handles payroll processing operations (salary calculation, payslips, bulk processing)
"""

from typing import List
from datetime import datetime, date
from decimal import Decimal
from beanie import PydanticObjectId
from beanie.operators import And, In

from app.models.payroll import Payroll, PayrollStatus
from app.models.employee import Employee
from app.models.attendance import Attendance, AttendanceStatus
from app.schemas.payroll_schemas import (
    PayrollCreate,
    PayrollUpdate,
    PayrollResponse,
    PayrollListResponse,
    PayrollFilter,
    PayslipResponse,
    BulkPayrollProcess,
)
from app.schemas.common_schemas import PaginationParams, PaginatedResponse, PaginationMeta
from app.utils.exceptions import NotFoundException, ConflictException, BadRequestException
from loguru import logger


class PayrollController:
    """Controller for payroll management operations"""
    
    @staticmethod
    async def create_payroll(payroll_data: PayrollCreate, created_by: str) -> Payroll:
        """
        Create payroll record
        
        Args:
            payroll_data: Payroll data
            created_by: User ID creating the payroll
            
        Returns:
            Payroll: Created payroll record
            
        Raises:
            ConflictException: If payroll already exists for the month
            NotFoundException: If employee not found
        """
        # Verify employee exists
        employee = await Employee.find_one(Employee.employee_code == payroll_data.employee_id)
        if not employee:
            raise NotFoundException(detail=f"Employee {payroll_data.employee_id}")
        
        # Check if payroll already exists for this month
        existing = await Payroll.find_one(
            And(
                Payroll.employee_id == payroll_data.employee_id,
                Payroll.month == payroll_data.month,
                Payroll.year == payroll_data.year
            )
        )
        if existing:
            raise ConflictException(
                detail=f"Payroll already exists for {payroll_data.month}/{payroll_data.year}"
            )
        
        # Calculate pay period dates
        from calendar import monthrange
        pay_period_start = date(payroll_data.year, payroll_data.month, 1)
        last_day = monthrange(payroll_data.year, payroll_data.month)[1]
        pay_period_end = date(payroll_data.year, payroll_data.month, last_day)
        
        # Create payroll with all required fields
        payroll = Payroll(
            employee_id=payroll_data.employee_id,
            employee_name=f"{employee.first_name} {employee.last_name}",
            employee_code=employee.employee_code,
            month=payroll_data.month,
            year=payroll_data.year,
            pay_period_start=pay_period_start,
            pay_period_end=pay_period_end,
            base_salary=employee.base_salary,
            basic_pay=float(payroll_data.basic_salary),
            hra=float(payroll_data.hra or 0),
            transport_allowance=float(payroll_data.transport_allowance or 0),
            medical_allowance=float(payroll_data.medical_allowance or 0),
            special_allowance=float(payroll_data.special_allowance or 0),
            bonus=float(payroll_data.bonus or 0),
            overtime_pay=float(payroll_data.overtime_pay or 0),
            pf=float(payroll_data.provident_fund or 0),
            esi=float(payroll_data.esi or 0),
            professional_tax=float(payroll_data.professional_tax or 0),
            income_tax=float(payroll_data.income_tax or 0),
            loan_deduction=float(payroll_data.loan_deduction or 0),
            working_days=payroll_data.working_days or 0,
            present_days=payroll_data.present_days or 0,
            leave_days=payroll_data.leave_days or 0,
            remarks=payroll_data.notes,
            status=PayrollStatus.DRAFT,
            created_at=datetime.utcnow(),
        )
        
        # Calculate totals
        payroll.calculate_totals()
        
        await payroll.insert()
        
        logger.info(f"Payroll created: {payroll_data.employee_id} - {payroll_data.month}/{payroll_data.year}")
        return payroll
    
    @staticmethod
    async def update_payroll(payroll_id: str, update_data: PayrollUpdate) -> Payroll:
        """
        Update payroll record
        
        Args:
            payroll_id: Payroll record ID
            update_data: Update data
            
        Returns:
            Payroll: Updated payroll record
            
        Raises:
            NotFoundException: If payroll not found
            BadRequestException: If trying to update paid payroll
        """
        payroll = await Payroll.get(PydanticObjectId(payroll_id))
        if not payroll:
            raise NotFoundException(detail="Payroll record")
        
        # Prevent updating paid payroll
        if payroll.status == PayrollStatus.PAID and update_data.status != PayrollStatus.PAID:
            raise BadRequestException(detail="Cannot modify paid payroll")
        
        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        
        # Convert all Decimal fields to float
        decimal_fields = [
            'basic_salary', 'hra', 'transport_allowance', 'medical_allowance',
            'special_allowance', 'other_allowance', 'bonus', 'overtime_pay',
            'provident_fund', 'esi', 'professional_tax', 'income_tax',
            'loan_deduction', 'other_deduction'
        ]
        for field in decimal_fields:
            if field in update_dict and update_dict[field] is not None:
                update_dict[field] = float(update_dict[field])
        
        for field, value in update_dict.items():
            if hasattr(payroll, field):
                setattr(payroll, field, value)
        
        # Recalculate totals
        payroll.calculate_totals()
        
        payroll.updated_at = datetime.utcnow()
        await payroll.save()
        
        logger.info(f"Payroll updated: {payroll.employee_id} - {payroll.month}/{payroll.year}")
        return payroll
    
    @staticmethod
    async def process_payroll(payroll_id: str, processed_by: str) -> Payroll:
        """
        Process payroll (mark as processed)
        
        Args:
            payroll_id: Payroll record ID
            processed_by: User ID processing the payroll
            
        Returns:
            Payroll: Processed payroll record
            
        Raises:
            NotFoundException: If payroll not found
            BadRequestException: If already processed
        """
        payroll = await Payroll.get(PydanticObjectId(payroll_id))
        if not payroll:
            raise NotFoundException(detail="Payroll record")
        
        if payroll.status == PayrollStatus.PROCESSED:
            raise BadRequestException(detail="Payroll already processed")
        
        if payroll.status == PayrollStatus.PAID:
            raise BadRequestException(detail="Payroll already paid")
        
        # Update status
        payroll.status = PayrollStatus.PROCESSED
        payroll.processed_by = processed_by
        payroll.updated_at = datetime.utcnow()
        
        await payroll.save()
        
        logger.info(f"Payroll processed: {payroll.employee_id} - {payroll.month}/{payroll.year}")
        return payroll
    
    @staticmethod
    async def mark_as_paid(payroll_id: str, payment_date: date) -> Payroll:
        """
        Mark payroll as paid
        
        Args:
            payroll_id: Payroll record ID
            payment_date: Payment date
            
        Returns:
            Payroll: Updated payroll record
            
        Raises:
            NotFoundException: If payroll not found
            BadRequestException: If not processed
        """
        payroll = await Payroll.get(PydanticObjectId(payroll_id))
        if not payroll:
            raise NotFoundException(detail="Payroll record")
        
        if payroll.status != PayrollStatus.PROCESSED:
            raise BadRequestException(detail="Payroll must be processed before marking as paid")
        
        # Update status
        payroll.status = PayrollStatus.PAID
        payroll.payment_date = payment_date
        payroll.updated_at = datetime.utcnow()
        
        await payroll.save()
        
        logger.info(f"Payroll marked as paid: {payroll.employee_id} - {payroll.month}/{payroll.year}")
        return payroll
    
    @staticmethod
    async def get_payroll(payroll_id: str) -> PayrollResponse:
        """
        Get payroll record by ID
        
        Args:
            payroll_id: Payroll record ID
            
        Returns:
            PayrollResponse: Payroll details
            
        Raises:
            NotFoundException: If payroll not found
        """
        payroll = await Payroll.get(PydanticObjectId(payroll_id))
        if not payroll:
            raise NotFoundException(detail="Payroll record")
        
        # Get employee name
        employee_name = None
        employee = await Employee.find_one(Employee.employee_code == payroll.employee_id)
        if employee:
            employee_name = f"{employee.first_name} {employee.last_name}"
        
        return PayrollResponse(
            id=str(payroll.id),
            employee_id=payroll.employee_id,
            employee_name=employee_name,
            month=payroll.month,
            year=payroll.year,
            status=payroll.status,
            basic_salary=payroll.basic_pay,
            hra=payroll.hra,
            transport_allowance=payroll.transport_allowance,
            medical_allowance=payroll.medical_allowance,
            special_allowance=payroll.special_allowance,
            other_allowance=0.0,  # Model uses other_earnings dict
            bonus=payroll.bonus,
            overtime_pay=payroll.overtime_pay,
            gross_salary=payroll.total_earnings,
            provident_fund=payroll.pf,
            esi=payroll.esi,
            professional_tax=payroll.professional_tax,
            income_tax=payroll.income_tax,
            loan_deduction=payroll.loan_deduction,
            other_deduction=0.0,  # Model uses other_deductions dict
            total_deductions=payroll.total_deductions,
            net_salary=payroll.net_salary,
            working_days=payroll.working_days,
            present_days=payroll.present_days,
            leave_days=payroll.leave_days,
            notes=payroll.remarks,
            processed_by=payroll.processed_by,
            processed_at=payroll.updated_at,
            payment_date=payroll.payment_date,
            created_at=payroll.created_at,
            updated_at=payroll.updated_at,
        )
    
    @staticmethod
    async def get_employee_payrolls(employee_id: str, pagination: PaginationParams) -> PaginatedResponse:
        """
        Get all payroll records for an employee
        
        Args:
            employee_id: Employee ID
            pagination: Pagination parameters
            
        Returns:
            PaginatedResponse: Paginated payroll records
        """
        # Get employee name
        employee = await Employee.find_one(Employee.employee_code == employee_id)
        if not employee:
            raise NotFoundException(detail=f"Employee {employee_id}")
        employee_name = f"{employee.first_name} {employee.last_name}"
        
        # Count total records
        total = await Payroll.find(
            Payroll.employee_id == employee_id
        ).count()
        
        # Query payroll records with pagination
        records = await Payroll.find(
            Payroll.employee_id == employee_id
        ).sort(-Payroll.year, -Payroll.month).skip(
            (pagination.page - 1) * pagination.page_size
        ).limit(pagination.page_size).to_list()
        
        items = [
            PayrollListResponse(
                id=str(record.id),
                employee_id=record.employee_id,
                employee_name=employee_name,
                month=record.month,
                year=record.year,
                status=record.status,
                gross_salary=record.total_earnings,
                total_deductions=record.total_deductions,
                net_salary=record.net_salary,
                payment_date=record.payment_date,
            )
            for record in records
        ]
        
        total_pages = (total + pagination.page_size - 1) // pagination.page_size
        
        return PaginatedResponse(
            data=items,
            meta=PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
        )
    
    @staticmethod
    async def generate_payslip(payroll_id: str) -> PayslipResponse:
        """
        Generate detailed payslip
        
        Args:
            payroll_id: Payroll record ID
            
        Returns:
            PayslipResponse: Detailed payslip
            
        Raises:
            NotFoundException: If payroll not found
        """
        payroll = await Payroll.get(PydanticObjectId(payroll_id))
        if not payroll:
            raise NotFoundException(detail="Payroll record")
        
        # Get employee details
        employee = await Employee.find_one(Employee.employee_code == payroll.employee_id)
        if not employee:
            raise NotFoundException(detail=f"Employee {payroll.employee_id}")
        
        employee_details = {
            "employee_id": employee.employee_code,
            "name": f"{employee.first_name} {employee.last_name}",
            "designation": employee.designation,
            "department": employee.department,
            "date_of_joining": str(employee.date_of_joining),
            "bank_account": {
                "account_number": employee.bank_account_number,
                "bank_name": employee.bank_name,
                "ifsc_code": employee.bank_ifsc
            } if employee.bank_account_number else None,
        }
        
        # Company details (would come from config in production)
        company_details = {
            "name": "FWC Company",
            "address": "Company Address",
            "city": "City",
            "state": "State",
            "country": "Country",
        }
        
        # Payment breakdown
        payment_breakdown = {
            "earnings": {
                "basic_salary": float(payroll.basic_pay),
                "hra": float(payroll.hra),
                "transport_allowance": float(payroll.transport_allowance),
                "medical_allowance": float(payroll.medical_allowance),
                "special_allowance": float(payroll.special_allowance),
                "other_allowance": 0.0,  # Model uses other_earnings dict
                "bonus": float(payroll.bonus),
                "overtime_pay": float(payroll.overtime_pay),
                "total": float(payroll.total_earnings),
            },
            "deductions": {
                "provident_fund": float(payroll.pf),
                "esi": float(payroll.esi),
                "professional_tax": float(payroll.professional_tax),
                "income_tax": float(payroll.income_tax),
                "loan_deduction": float(payroll.loan_deduction),
                "other_deduction": 0.0,  # Model uses other_deductions dict
                "total": float(payroll.total_deductions),
            },
            "attendance": {
                "working_days": payroll.working_days,
                "present_days": payroll.present_days,
                "leave_days": payroll.leave_days,
            },
            "net_salary": float(payroll.net_salary),
        }
        
        # Get payroll response
        payroll_response = await PayrollController.get_payroll(payroll_id)
        
        return PayslipResponse(
            payroll=payroll_response,
            employee_details=employee_details,
            company_details=company_details,
            payment_breakdown=payment_breakdown,
        )
    
    @staticmethod
    async def bulk_process_payroll(request: BulkPayrollProcess, processed_by: str) -> dict:
        """
        Process payroll for multiple employees
        
        Args:
            request: Bulk payroll processing request
            processed_by: User ID processing payrolls
            
        Returns:
            dict: Processing results
        """
        results = {
            "total": 0,
            "successful": 0,
            "failed": 0,
            "errors": []
        }
        
        # Get employees to process
        if request.employee_ids:
            employees = await Employee.find(
                In(Employee.employee_code, request.employee_ids)
            ).to_list()
        else:
            # Get all active employees
            from app.models.employee import EmploymentStatus
            employees = await Employee.find(
                Employee.employment_status == EmploymentStatus.ACTIVE
            ).to_list()
        
        results["total"] = len(employees)
        
        for employee in employees:
            try:
                # Check if payroll already exists
                existing = await Payroll.find_one(
                    And(
                        Payroll.employee_id == Employee.employee_code,
                        Payroll.month == request.month,
                        Payroll.year == request.year
                    )
                )
                
                if existing:
                    results["errors"].append({
                        "employee_id": employee.employee_code,
                        "error": "Payroll already exists"
                    })
                    results["failed"] += 1
                    continue
                
                # Auto-calculate from attendance if requested
                if request.auto_calculate:
                    # Get attendance summary for the month
                    from app.controllers.attendance_controller import AttendanceController
                    
                    try:
                        summary = await AttendanceController.get_attendance_summary(
                            employee.employee_code,
                            request.month,
                            request.year
                        )
                        working_days = summary.total_days - summary.holidays
                        present_days = summary.present_days
                        leave_days = summary.leaves
                    except:
                        # Fallback to default values
                        working_days = 30
                        present_days = 22
                        leave_days = 0
                else:
                    working_days = 30
                    present_days = 22
                    leave_days = 0
                
                # Create payroll with basic salary
                payroll = Payroll(
                    employee_id=employee.employee_code,
                    month=request.month,
                    year=request.year,
                    basic_salary=employee.salary,
                    working_days=working_days,
                    present_days=present_days,
                    leave_days=leave_days,
                    status=PayrollStatus.DRAFT,
                    created_at=datetime.utcnow(),
                )
                
                payroll.calculate_totals()
                await payroll.insert()
                
                results["successful"] += 1
                logger.info(f"Bulk payroll created: {employee.employee_code}")
                
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({
                    "employee_id": employee.employee_code,
                    "error": str(e)
                })
                logger.error(f"Failed to create payroll for {employee.employee_code}: {str(e)}")
        
        logger.info(f"Bulk payroll processing completed: {results['successful']}/{results['total']} successful")
        return results

