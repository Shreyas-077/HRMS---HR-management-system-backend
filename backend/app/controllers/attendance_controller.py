"""
Attendance Controller
Handles attendance tracking operations (check-in/out, summaries, statistics)
"""

from typing import List, Optional
from datetime import datetime, date, timedelta
from decimal import Decimal
from beanie import PydanticObjectId
from beanie.operators import And, GTE, LTE

from app.models.attendance import Attendance, AttendanceStatus
from app.models.employee import Employee
from app.schemas.attendance_schemas import (
    AttendanceCheckIn,
    AttendanceCheckOut,
    AttendanceCreate,
    AttendanceUpdate,
    AttendanceResponse,
    AttendanceListResponse,
    AttendanceFilter,
    AttendanceSummary,
    MonthlyAttendanceRequest,
)
from app.schemas.common_schemas import PaginationParams, PaginatedResponse, PaginationMeta
from app.utils.exceptions import NotFoundException, BadRequestException, ConflictException
from loguru import logger


class AttendanceController:
    """Controller for attendance management operations"""
    
    @staticmethod
    async def check_in(check_in_data: AttendanceCheckIn, user_id: str) -> Attendance:
        """
        Employee check-in
        
        Args:
            check_in_data: Check-in data
            user_id: User ID performing check-in
            
        Returns:
            Attendance: Created attendance record
            
        Raises:
            ConflictException: If already checked in today
            NotFoundException: If employee not found
        """
        # Verify employee exists
        employee = await Employee.find_one(Employee.employee_code == check_in_data.employee_id)
        if not employee:
            raise NotFoundException(detail=f"Employee {check_in_data.employee_id}")
        
        # Check if already checked in today
        today = datetime.utcnow().date()
        existing = await Attendance.find_one(
            And(
                Attendance.employee_id == check_in_data.employee_id,
                Attendance.date == today
            )
        )
        if existing and existing.check_in_time:
            raise ConflictException(detail="Already checked in today")
        
        # Create attendance record
        check_in_datetime = check_in_data.check_in_time or datetime.utcnow()
        check_in_time_only = check_in_datetime.time()
        
        # Determine if late (assuming work starts at 9:00 AM)
        work_start_time = check_in_datetime.replace(hour=9, minute=0, second=0, microsecond=0)
        is_late = check_in_datetime > work_start_time
        late_minutes = int((check_in_datetime - work_start_time).total_seconds() / 60) if is_late else 0
        
        attendance = Attendance(
            employee_id=check_in_data.employee_id,
            employee_name=f"{employee.first_name} {employee.last_name}",
            date=today,
            status=AttendanceStatus.PRESENT,
            check_in_time=check_in_time_only,
            is_late=is_late,
            late_by_minutes=late_minutes,
            check_in_location=check_in_data.location,
            remarks=check_in_data.notes,
            created_at=datetime.utcnow(),
        )
        
        await attendance.insert()
        
        logger.info(f"Check-in recorded for employee: {check_in_data.employee_id}")
        return attendance
    
    @staticmethod
    async def check_out(attendance_id: str, check_out_data: AttendanceCheckOut) -> Attendance:
        """
        Employee check-out
        
        Args:
            attendance_id: Attendance record ID
            check_out_data: Check-out data
            
        Returns:
            Attendance: Updated attendance record
            
        Raises:
            NotFoundException: If attendance record not found
            BadRequestException: If not checked in
        """
        attendance = await Attendance.get(PydanticObjectId(attendance_id))
        if not attendance:
            raise NotFoundException(detail="Attendance record")
        
        if not attendance.check_in_time:
            raise BadRequestException(detail="Cannot check out without checking in")
        
        if attendance.check_out_time:
            raise ConflictException(detail="Already checked out")
        
        # Update check-out time
        check_out_datetime = check_out_data.check_out_time or datetime.utcnow()
        check_out_time_only = check_out_datetime.time()
        attendance.check_out_time = check_out_time_only
        
        # Calculate total hours (combine date with times to get datetime for calculation)
        check_in_datetime = datetime.combine(attendance.date, attendance.check_in_time)
        check_out_full_datetime = datetime.combine(attendance.date, check_out_time_only)
        time_diff = check_out_full_datetime - check_in_datetime
        total_hours = time_diff.total_seconds() / 3600
        attendance.total_hours = round(total_hours, 2)
        
        # Update location and notes if provided
        if check_out_data.location:
            attendance.check_out_location = check_out_data.location
        if check_out_data.notes:
            attendance.remarks = (attendance.remarks or "") + f"\n{check_out_data.notes}"
        
        attendance.updated_at = datetime.utcnow()
        await attendance.save()
        
        logger.info(f"Check-out recorded for employee: {attendance.employee_id}, Hours: {total_hours}")
        return attendance
    
    @staticmethod
    async def create_attendance(attendance_data: AttendanceCreate) -> Attendance:
        """
        Create attendance record (admin/HR function)
        
        Args:
            attendance_data: Attendance data
            
        Returns:
            Attendance: Created attendance record
            
        Raises:
            ConflictException: If record already exists for the date
        """
        # Check if record already exists
        existing = await Attendance.find_one(
            And(
                Attendance.employee_id == attendance_data.employee_id,
                Attendance.date == attendance_data.date
            )
        )
        if existing:
            raise ConflictException(detail=f"Attendance record already exists for {attendance_data.date}")
        
        # Get employee details
        employee = await Employee.find_one(Employee.employee_code == attendance_data.employee_id)
        if not employee:
            raise NotFoundException(detail=f"Employee {attendance_data.employee_id}")
        
        # Calculate total hours if both check-in and check-out provided
        total_hours = attendance_data.total_hours
        check_in_time_only = None
        check_out_time_only = None
        
        if attendance_data.check_in_time:
            check_in_time_only = attendance_data.check_in_time.time() if isinstance(attendance_data.check_in_time, datetime) else attendance_data.check_in_time
        
        if attendance_data.check_out_time:
            check_out_time_only = attendance_data.check_out_time.time() if isinstance(attendance_data.check_out_time, datetime) else attendance_data.check_out_time
        
        if check_in_time_only and check_out_time_only and not total_hours:
            check_in_dt = datetime.combine(attendance_data.date, check_in_time_only)
            check_out_dt = datetime.combine(attendance_data.date, check_out_time_only)
            time_diff = check_out_dt - check_in_dt
            total_hours = time_diff.total_seconds() / 3600
        
        attendance = Attendance(
            employee_id=attendance_data.employee_id,
            employee_name=f"{employee.first_name} {employee.last_name}",
            date=attendance_data.date,
            status=attendance_data.status,
            check_in_time=check_in_time_only,
            check_out_time=check_out_time_only,
            total_hours=total_hours,
            is_late=attendance_data.is_late or False,
            check_in_location=attendance_data.location,
            remarks=attendance_data.notes,
            created_at=datetime.utcnow(),
        )
        
        await attendance.insert()
        
        logger.info(f"Attendance record created: {attendance_data.employee_id} - {attendance_data.date}")
        return attendance
    
    @staticmethod
    async def update_attendance(attendance_id: str, update_data: AttendanceUpdate) -> Attendance:
        """
        Update attendance record
        
        Args:
            attendance_id: Attendance record ID
            update_data: Update data
            
        Returns:
            Attendance: Updated attendance record
            
        Raises:
            NotFoundException: If attendance record not found
        """
        attendance = await Attendance.get(PydanticObjectId(attendance_id))
        if not attendance:
            raise NotFoundException(detail="Attendance record")
        
        # Update fields with proper type conversion and field mapping
        update_dict = update_data.model_dump(exclude_unset=True)
        
        # Convert datetime to time for check-in/check-out
        if 'check_in_time' in update_dict and update_dict['check_in_time']:
            if isinstance(update_dict['check_in_time'], datetime):
                attendance.check_in_time = update_dict['check_in_time'].time()
            else:
                attendance.check_in_time = update_dict['check_in_time']
        
        if 'check_out_time' in update_dict and update_dict['check_out_time']:
            if isinstance(update_dict['check_out_time'], datetime):
                attendance.check_out_time = update_dict['check_out_time'].time()
            else:
                attendance.check_out_time = update_dict['check_out_time']
        
        # Map schema fields to model fields
        field_mapping = {
            'location': 'check_in_location',
            'notes': 'remarks'
        }
        
        for field, value in update_dict.items():
            if field in ['check_in_time', 'check_out_time']:
                continue  # Already handled above
            model_field = field_mapping.get(field, field)
            if hasattr(attendance, model_field):
                setattr(attendance, model_field, value)
        
        # Recalculate total hours if times updated
        if attendance.check_in_time and attendance.check_out_time:
            check_in_dt = datetime.combine(attendance.date, attendance.check_in_time)
            check_out_dt = datetime.combine(attendance.date, attendance.check_out_time)
            time_diff = check_out_dt - check_in_dt
            attendance.total_hours = time_diff.total_seconds() / 3600
        
        attendance.updated_at = datetime.utcnow()
        await attendance.save()
        
        logger.info(f"Attendance record updated: {attendance.employee_id} - {attendance.date}")
        return attendance
    
    @staticmethod
    async def get_attendance(attendance_id: str) -> AttendanceResponse:
        """
        Get attendance record by ID
        
        Args:
            attendance_id: Attendance record ID
            
        Returns:
            AttendanceResponse: Attendance details
            
        Raises:
            NotFoundException: If attendance record not found
        """
        attendance = await Attendance.get(PydanticObjectId(attendance_id))
        if not attendance:
            raise NotFoundException(detail="Attendance record")
        
        # Get employee name
        employee_name = None
        employee = await Employee.find_one(Employee.employee_code == attendance.employee_id)
        if employee:
            employee_name = f"{employee.first_name} {employee.last_name}"
        
        return AttendanceResponse(
            id=str(attendance.id),
            employee_id=attendance.employee_id,
            employee_name=employee_name,
            date=attendance.date,
            status=attendance.status,
            check_in_time=attendance.check_in_time,
            check_out_time=attendance.check_out_time,
            total_hours=attendance.total_hours,
            is_late=attendance.is_late,
            location=attendance.check_in_location or attendance.check_out_location,
            notes=attendance.remarks,
            approved_by=attendance.approved_by,
            created_at=attendance.created_at,
            updated_at=attendance.updated_at,
        )
    
    @staticmethod
    async def get_employee_attendance(
        employee_id: str,
        pagination: PaginationParams,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> PaginatedResponse:
        """
        Get attendance records for an employee within date range
        
        Args:
            employee_id: Employee ID
            pagination: Pagination parameters
            start_date: Start date (optional)
            end_date: End date (optional)
            
        Returns:
            PaginatedResponse: Paginated attendance records
        """
        # Get employee name
        employee = await Employee.find_one(Employee.employee_code == employee_id)
        if not employee:
            raise NotFoundException(detail=f"Employee {employee_id}")
        employee_name = f"{employee.first_name} {employee.last_name}"
        
        # Build query
        query_conditions = [Attendance.employee_id == employee_id]
        if start_date:
            query_conditions.append(GTE(Attendance.date, start_date))
        if end_date:
            query_conditions.append(LTE(Attendance.date, end_date))
        
        # Count total
        total = await Attendance.find(And(*query_conditions)).count()
        
        # Query attendance records with pagination
        records = await Attendance.find(
            And(*query_conditions)
        ).sort(-Attendance.date).skip(
            (pagination.page - 1) * pagination.page_size
        ).limit(pagination.page_size).to_list()
        
        items = [
            AttendanceListResponse(
                id=str(record.id),
                employee_id=record.employee_id,
                employee_name=employee_name,
                date=record.date,
                status=record.status,
                check_in_time=record.check_in_time,
                check_out_time=record.check_out_time,
                total_hours=record.total_hours,
                is_late=record.is_late,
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
    async def get_attendance_summary(
        employee_id: str,
        month: int,
        year: int
    ) -> AttendanceSummary:
        """
        Get monthly attendance summary for an employee
        
        Args:
            employee_id: Employee ID
            month: Month (1-12)
            year: Year
            
        Returns:
            AttendanceSummary: Attendance summary
        """
        # Get employee
        employee = await Employee.find_one(Employee.employee_code == employee_id)
        if not employee:
            raise NotFoundException(detail=f"Employee {employee_id}")
        
        employee_name = f"{employee.first_name} {employee.last_name}"
        
        # Get date range for the month
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        # Get attendance records
        records = await Attendance.find(
            And(
                Attendance.employee_id == employee_id,
                GTE(Attendance.date, start_date),
                LTE(Attendance.date, end_date)
            )
        ).to_list()
        
        # Calculate statistics
        total_days = (end_date - start_date).days + 1
        present_days = len([r for r in records if r.status == AttendanceStatus.PRESENT])
        absent_days = len([r for r in records if r.status == AttendanceStatus.ABSENT])
        half_days = len([r for r in records if r.status == AttendanceStatus.HALF_DAY])
        leaves = len([r for r in records if r.status == AttendanceStatus.LEAVE])
        holidays = len([r for r in records if r.status in [AttendanceStatus.HOLIDAY, AttendanceStatus.WEEKEND]])
        late_arrivals = len([r for r in records if r.is_late])
        
        # Calculate total hours
        total_hours = sum((r.total_hours for r in records if r.total_hours), Decimal("0.0"))
        
        # Calculate averages
        working_days = present_days + half_days
        average_hours = total_hours / working_days if working_days > 0 else Decimal("0.0")
        
        # Calculate attendance percentage
        total_working_days = total_days - holidays
        attendance_percentage = (present_days / total_working_days * 100) if total_working_days > 0 else Decimal("0.0")
        
        return AttendanceSummary(
            employee_id=employee_id,
            employee_name=employee_name,
            period=f"{start_date.strftime('%B %Y')}",
            total_days=total_days,
            present_days=present_days,
            absent_days=absent_days,
            half_days=half_days,
            leaves=leaves,
            holidays=holidays,
            late_arrivals=late_arrivals,
            total_hours=total_hours,
            average_hours_per_day=round(average_hours, 2),
            attendance_percentage=round(attendance_percentage, 2),
        )

