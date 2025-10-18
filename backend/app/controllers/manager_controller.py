"""
Manager Controller
Handles business logic for manager-specific operations (team management, approvals)
"""

from datetime import datetime, timedelta
from typing import List, Optional
from decimal import Decimal

from beanie import PydanticObjectId
from beanie.operators import And, In, GTE, LTE
from loguru import logger

from ..models.employee import Employee, EmploymentStatus
from ..models.attendance import Attendance
from ..models.performance import Performance, ReviewStatus
from ..models.payroll import Payroll
from ..schemas.employee_schemas import EmployeeResponse, EmployeeListResponse
from ..schemas.attendance_schemas import AttendanceResponse
from ..schemas.performance_schemas import PerformanceResponse
from ..schemas.common_schemas import PaginationParams, PaginationMeta
from ..utils.exceptions import NotFoundException, BadRequestException, UnauthorizedException


class ManagerController:
    """Controller for manager-specific operations"""
    
    @staticmethod
    async def get_team_members(
        manager_id: str,
        pagination: PaginationParams,
        status: Optional[EmploymentStatus] = None
    ) -> EmployeeListResponse:
        """Get all team members reporting to a manager"""
        try:
            # Verify manager exists
            manager = await Employee.get(manager_id)
            if not manager:
                raise NotFoundException(f"Manager not found with ID: {manager_id}")
            
            # Build query filters
            filters = [Employee.manager_id == PydanticObjectId(manager_id)]
            
            if status:
                filters.append(Employee.status == status)
            
            # Build query
            query = Employee.find(And(*filters))
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            employees = await query.sort(Employee.first_name).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to response
            employee_responses = []
            for emp in employees:
                response_data = emp.model_dump()
                response_data["id"] = str(emp.id)
                if emp.manager_id:
                    response_data["manager_id"] = str(emp.manager_id)
                    response_data["manager_name"] = f"{manager.first_name} {manager.last_name}"
                employee_responses.append(EmployeeResponse(**response_data))
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            pagination_meta = PaginationMeta(
                page=pagination.page,
                page_size=pagination.page_size,
                total=total,
                total_pages=total_pages,
                has_next=pagination.page < total_pages,
                has_previous=pagination.page > 1
            )
            
            logger.info(f"Retrieved {len(employee_responses)} team members for manager {manager.employee_id}")
            
            return EmployeeListResponse(
                employees=employee_responses,
                pagination=pagination_meta
            )
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching team members: {str(e)}")
            raise BadRequestException(f"Failed to fetch team members: {str(e)}")
    
    @staticmethod
    async def get_team_attendance_summary(
        manager_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> dict:
        """Get attendance summary for all team members"""
        try:
            # Verify manager exists
            manager = await Employee.get(manager_id)
            if not manager:
                raise NotFoundException(f"Manager not found with ID: {manager_id}")
            
            # Get all team members
            team_members = await Employee.find(
                Employee.manager_id == PydanticObjectId(manager_id)
            ).to_list()
            
            if not team_members:
                return {
                    "manager_id": manager_id,
                    "manager_name": f"{manager.first_name} {manager.last_name}",
                    "start_date": start_date,
                    "end_date": end_date,
                    "team_size": 0,
                    "team_attendance": []
                }
            
            # Get attendance for all team members
            team_member_ids = [emp.id for emp in team_members]
            
            attendance_records = await Attendance.find(
                And(
                    In(Attendance.employee_id, team_member_ids),
                    GTE(Attendance.date, start_date),
                    LTE(Attendance.date, end_date)
                )
            ).to_list()
            
            # Calculate summary for each team member
            team_attendance = []
            
            for emp in team_members:
                emp_records = [a for a in attendance_records if a.employee_id == emp.id]
                
                present_count = len([a for a in emp_records if a.status == "PRESENT"])
                absent_count = len([a for a in emp_records if a.status == "ABSENT"])
                late_count = len([a for a in emp_records if a.is_late])
                total_hours = sum([a.total_hours or Decimal(0) for a in emp_records])
                
                # Calculate working days (excluding weekends)
                working_days = 0
                current_date = start_date.date()
                end = end_date.date()
                while current_date <= end:
                    if current_date.weekday() < 5:  # Monday to Friday
                        working_days += 1
                    current_date += timedelta(days=1)
                
                attendance_percentage = (present_count / working_days * 100) if working_days > 0 else 0
                
                team_attendance.append({
                    "employee_id": emp.employee_id,
                    "employee_name": f"{emp.first_name} {emp.last_name}",
                    "department": emp.department,
                    "present_days": present_count,
                    "absent_days": absent_count,
                    "late_days": late_count,
                    "total_hours": float(total_hours),
                    "working_days": working_days,
                    "attendance_percentage": round(attendance_percentage, 2)
                })
            
            # Calculate overall team statistics
            total_present = sum([t["present_days"] for t in team_attendance])
            total_absent = sum([t["absent_days"] for t in team_attendance])
            total_late = sum([t["late_days"] for t in team_attendance])
            total_team_hours = sum([t["total_hours"] for t in team_attendance])
            
            logger.info(f"Generated attendance summary for {len(team_members)} team members")
            
            return {
                "manager_id": manager_id,
                "manager_name": f"{manager.first_name} {manager.last_name}",
                "start_date": start_date,
                "end_date": end_date,
                "team_size": len(team_members),
                "total_present_days": total_present,
                "total_absent_days": total_absent,
                "total_late_days": total_late,
                "total_team_hours": total_team_hours,
                "team_attendance": team_attendance
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error generating team attendance summary: {str(e)}")
            raise BadRequestException(f"Failed to generate team attendance summary: {str(e)}")
    
    @staticmethod
    async def get_pending_performance_reviews(manager_id: str) -> List[PerformanceResponse]:
        """Get performance reviews pending completion by manager"""
        try:
            # Verify manager exists
            manager = await Employee.get(manager_id)
            if not manager:
                raise NotFoundException(f"Manager not found with ID: {manager_id}")
            
            # Get pending reviews where manager is the reviewer
            pending_reviews = await Performance.find(
                And(
                    Performance.reviewer_id == PydanticObjectId(manager_id),
                    Performance.status == ReviewStatus.DRAFT
                )
            ).sort(Performance.review_end_date).to_list()
            
            # Convert to response with employee names
            review_responses = []
            
            for review in pending_reviews:
                employee = await Employee.get(review.employee_id)
                employee_name = f"{employee.first_name} {employee.last_name}" if employee else "Unknown"
                
                response_data = review.model_dump()
                response_data["id"] = str(review.id)
                response_data["employee_id"] = str(review.employee_id)
                response_data["reviewer_id"] = str(review.reviewer_id)
                response_data["employee_name"] = employee_name
                review_responses.append(PerformanceResponse(**response_data))
            
            logger.info(f"Retrieved {len(review_responses)} pending reviews for manager {manager.employee_id}")
            
            return review_responses
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching pending reviews: {str(e)}")
            raise BadRequestException(f"Failed to fetch pending reviews: {str(e)}")
    
    @staticmethod
    async def get_team_statistics(manager_id: str) -> dict:
        """Get comprehensive statistics for manager's team"""
        try:
            # Verify manager exists
            manager = await Employee.get(manager_id)
            if not manager:
                raise NotFoundException(f"Manager not found with ID: {manager_id}")
            
            # Get all team members
            team_members = await Employee.find(
                Employee.manager_id == PydanticObjectId(manager_id)
            ).to_list()
            
            if not team_members:
                return {
                    "manager_id": manager_id,
                    "manager_name": f"{manager.first_name} {manager.last_name}",
                    "team_size": 0,
                    "active_employees": 0,
                    "by_department": {},
                    "by_employment_type": {},
                    "pending_reviews": 0,
                    "average_team_rating": 0
                }
            
            team_member_ids = [emp.id for emp in team_members]
            
            # Calculate team statistics
            active_count = len([e for e in team_members if e.status == EmploymentStatus.ACTIVE])
            
            # Group by department
            by_department = {}
            for emp in team_members:
                dept = emp.department
                by_department[dept] = by_department.get(dept, 0) + 1
            
            # Group by employment type
            by_type = {}
            for emp in team_members:
                emp_type = emp.employment_type.value
                by_type[emp_type] = by_type.get(emp_type, 0) + 1
            
            # Get pending performance reviews
            pending_reviews = await Performance.find(
                And(
                    Performance.reviewer_id == PydanticObjectId(manager_id),
                    Performance.status == ReviewStatus.DRAFT
                )
            ).count()
            
            # Get completed reviews for average rating
            completed_reviews = await Performance.find(
                And(
                    In(Performance.employee_id, team_member_ids),
                    Performance.status == ReviewStatus.COMPLETED
                )
            ).to_list()
            
            # Calculate average rating
            if completed_reviews:
                total_rating = sum([r.overall_rating for r in completed_reviews if r.overall_rating])
                average_rating = total_rating / len(completed_reviews) if completed_reviews else 0
            else:
                average_rating = 0
            
            # Get current month attendance stats
            current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            current_month_attendance = await Attendance.find(
                And(
                    In(Attendance.employee_id, team_member_ids),
                    GTE(Attendance.date, current_month_start)
                )
            ).to_list()
            
            present_days = len([a for a in current_month_attendance if a.status == "PRESENT"])
            late_days = len([a for a in current_month_attendance if a.is_late])
            
            logger.info(f"Generated team statistics for manager {manager.employee_id}")
            
            return {
                "manager_id": manager_id,
                "manager_name": f"{manager.first_name} {manager.last_name}",
                "team_size": len(team_members),
                "active_employees": active_count,
                "by_department": by_department,
                "by_employment_type": by_type,
                "pending_reviews": pending_reviews,
                "average_team_rating": round(average_rating, 2),
                "current_month_attendance": {
                    "present_days": present_days,
                    "late_days": late_days
                }
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error generating team statistics: {str(e)}")
            raise BadRequestException(f"Failed to generate team statistics: {str(e)}")
    
    @staticmethod
    async def verify_manager_authority(manager_id: str, employee_id: str) -> bool:
        """Verify if a manager has authority over an employee"""
        try:
            # Try employee_code first, then ObjectId
            employee = await Employee.find_one(Employee.employee_code == employee_id)
            if not employee:
                try:
                    employee = await Employee.get(PydanticObjectId(employee_id))
                except:
                    pass
            
            if not employee:
                raise NotFoundException(f"Employee not found with ID/code: {employee_id}")
            
            # Check if the manager_id matches the employee's manager
            if not employee.manager_id or str(employee.manager_id) != manager_id:
                return False
            
            return True
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error verifying manager authority: {str(e)}")
            raise BadRequestException(f"Failed to verify manager authority: {str(e)}")
    
    @staticmethod
    async def get_team_member_details(manager_id: str, employee_id: str) -> EmployeeResponse:
        """Get detailed information about a team member"""
        try:
            # Verify manager authority
            has_authority = await ManagerController.verify_manager_authority(manager_id, employee_id)
            if not has_authority:
                raise UnauthorizedException("You don't have authority over this employee")
            
            # Get employee details - try employee_code first, then ObjectId
            employee = await Employee.find_one(Employee.employee_code == employee_id)
            if not employee:
                try:
                    employee = await Employee.get(PydanticObjectId(employee_id))
                except:
                    pass
            
            if not employee:
                raise NotFoundException(f"Employee not found with ID/code: {employee_id}")
            
            # Get manager name
            manager = await Employee.get(manager_id)
            manager_name = f"{manager.first_name} {manager.last_name}" if manager else None
            
            # Convert to response
            response_data = employee.model_dump()
            response_data["id"] = str(employee.id)
            if employee.manager_id:
                response_data["manager_id"] = str(employee.manager_id)
                response_data["manager_name"] = manager_name
            
            logger.info(f"Manager {manager_id} retrieved details for employee {employee.employee_id}")
            
            return EmployeeResponse(**response_data)
            
        except (NotFoundException, UnauthorizedException):
            raise
        except Exception as e:
            logger.error(f"Error fetching team member details: {str(e)}")
            raise BadRequestException(f"Failed to fetch team member details: {str(e)}")
    
    @staticmethod
    async def get_team_payroll_summary(manager_id: str, month: int, year: int) -> dict:
        """Get payroll summary for all team members for a specific month"""
        try:
            # Verify manager exists
            manager = await Employee.get(manager_id)
            if not manager:
                raise NotFoundException(f"Manager not found with ID: {manager_id}")
            
            # Get all team members
            team_members = await Employee.find(
                Employee.manager_id == PydanticObjectId(manager_id)
            ).to_list()
            
            if not team_members:
                return {
                    "manager_id": manager_id,
                    "manager_name": f"{manager.first_name} {manager.last_name}",
                    "month": month,
                    "year": year,
                    "team_size": 0,
                    "total_payroll": 0,
                    "processed_count": 0,
                    "pending_count": 0
                }
            
            team_member_ids = [emp.id for emp in team_members]
            
            # Get payroll records for the month
            payroll_records = await Payroll.find(
                And(
                    In(Payroll.employee_id, team_member_ids),
                    Payroll.month == month,
                    Payroll.year == year
                )
            ).to_list()
            
            # Calculate summary
            total_payroll = sum([p.net_salary for p in payroll_records])
            processed_count = len([p for p in payroll_records if p.status != "DRAFT"])
            pending_count = len([p for p in payroll_records if p.status == "DRAFT"])
            
            # Get payroll details for each team member
            team_payroll = []
            for emp in team_members:
                emp_payroll = next((p for p in payroll_records if p.employee_id == emp.id), None)
                
                team_payroll.append({
                    "employee_id": emp.employee_id,
                    "employee_name": f"{emp.first_name} {emp.last_name}",
                    "department": emp.department,
                    "has_payroll": emp_payroll is not None,
                    "net_salary": float(emp_payroll.net_salary) if emp_payroll else 0,
                    "status": emp_payroll.status.value if emp_payroll else "NOT_CREATED"
                })
            
            logger.info(f"Generated payroll summary for {len(team_members)} team members")
            
            return {
                "manager_id": manager_id,
                "manager_name": f"{manager.first_name} {manager.last_name}",
                "month": month,
                "year": year,
                "team_size": len(team_members),
                "total_payroll": float(total_payroll),
                "processed_count": processed_count,
                "pending_count": pending_count,
                "team_payroll": team_payroll
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error generating team payroll summary: {str(e)}")
            raise BadRequestException(f"Failed to generate team payroll summary: {str(e)}")

