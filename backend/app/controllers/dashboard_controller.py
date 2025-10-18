"""
Dashboard Controller
Handles business logic for role-specific dashboard statistics and analytics
"""

from datetime import datetime, timedelta
from typing import Dict, Any
from decimal import Decimal

from beanie import PydanticObjectId
from beanie.operators import And, In, GTE, LTE
from loguru import logger

from ..models.employee import Employee, EmploymentStatus, EmploymentType
from ..models.attendance import Attendance, AttendanceStatus
from ..models.payroll import Payroll, PayrollStatus
from ..models.performance import Performance, ReviewStatus
from ..models.job import Job, JobStatus
from ..models.application import Application, ApplicationStatus
from ..models.interview import Interview, InterviewStatus
from ..models.candidate import Candidate
from ..utils.exceptions import NotFoundException, BadRequestException


class DashboardController:
    """Controller for dashboard analytics and statistics"""
    
    @staticmethod
    async def get_admin_dashboard() -> Dict[str, Any]:
        """Get comprehensive dashboard for admin users"""
        try:
            # Employee Statistics
            total_employees = await Employee.find().count()
            active_employees = await Employee.find(Employee.employment_status == EmploymentStatus.ACTIVE).count()
            
            # By department
            all_employees = await Employee.find().to_list()
            by_department = {}
            for emp in all_employees:
                dept = emp.department
                by_department[dept] = by_department.get(dept, 0) + 1
            
            # By employment type
            by_type = {}
            for emp in all_employees:
                emp_type = emp.employment_type.value
                by_type[emp_type] = by_type.get(emp_type, 0) + 1
            
            # New joiners this month
            current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            new_joiners = await Employee.find(
                GTE(Employee.date_of_joining, current_month_start)
            ).count()
            
            # Recruitment Pipeline
            total_jobs = await Job.find().count()
            open_jobs = await Job.find(Job.status == JobStatus.OPEN).count()
            total_applications = await Application.find().count()
            pending_applications = await Application.find(
                Application.status == ApplicationStatus.UNDER_REVIEW
            ).count()
            shortlisted_applications = await Application.find(
                Application.status == ApplicationStatus.SHORTLISTED
            ).count()
            
            # Interviews
            total_interviews = await Interview.find().count()
            scheduled_interviews = await Interview.find(
                Interview.status == InterviewStatus.SCHEDULED
            ).count()
            
            # Get upcoming interviews (next 7 days)
            today = datetime.utcnow()
            next_week = today + timedelta(days=7)
            upcoming_interviews = await Interview.find(
                And(
                    Interview.status == InterviewStatus.SCHEDULED,
                    GTE(Interview.scheduled_date, today),
                    LTE(Interview.scheduled_date, next_week)
                )
            ).count()
            
            # Attendance Overview (current month)
            current_month_attendance = await Attendance.find(
                GTE(Attendance.date, current_month_start)
            ).to_list()
            
            present_days = len([a for a in current_month_attendance if a.status == AttendanceStatus.PRESENT])
            absent_days = len([a for a in current_month_attendance if a.status == AttendanceStatus.ABSENT])
            late_arrivals = len([a for a in current_month_attendance if a.is_late])
            
            # Payroll Summary (current month)
            current_month = datetime.utcnow().month
            current_year = datetime.utcnow().year
            
            payroll_records = await Payroll.find(
                And(
                    Payroll.month == current_month,
                    Payroll.year == current_year
                )
            ).to_list()
            
            total_payroll = sum([p.net_salary for p in payroll_records])
            processed_payroll = len([p for p in payroll_records if p.status == PayrollStatus.PROCESSED])
            paid_payroll = len([p for p in payroll_records if p.status == PayrollStatus.PAID])
            pending_payroll = len([p for p in payroll_records if p.status == PayrollStatus.DRAFT])
            
            # Performance Reviews
            total_reviews = await Performance.find().count()
            pending_reviews = await Performance.find(
                Performance.status == ReviewStatus.DRAFT
            ).count()
            in_review = await Performance.find(
                Performance.status == ReviewStatus.IN_REVIEW
            ).count()
            completed_reviews = await Performance.find(
                Performance.status == ReviewStatus.COMPLETED
            ).count()
            
            logger.info("Generated admin dashboard")
            
            return {
                "employee_stats": {
                    "total": total_employees,
                    "active": active_employees,
                    "by_department": by_department,
                    "by_employment_type": by_type,
                    "new_joiners_this_month": new_joiners
                },
                "recruitment_pipeline": {
                    "total_jobs": total_jobs,
                    "open_jobs": open_jobs,
                    "total_applications": total_applications,
                    "pending_applications": pending_applications,
                    "shortlisted_applications": shortlisted_applications,
                    "total_interviews": total_interviews,
                    "scheduled_interviews": scheduled_interviews,
                    "upcoming_interviews_next_7_days": upcoming_interviews
                },
                "attendance_overview": {
                    "present_days": present_days,
                    "absent_days": absent_days,
                    "late_arrivals": late_arrivals,
                    "month": current_month,
                    "year": current_year
                },
                "payroll_summary": {
                    "total_payroll": float(total_payroll),
                    "processed_count": processed_payroll,
                    "paid_count": paid_payroll,
                    "pending_count": pending_payroll,
                    "month": current_month,
                    "year": current_year
                },
                "performance_reviews": {
                    "total": total_reviews,
                    "pending": pending_reviews,
                    "in_review": in_review,
                    "completed": completed_reviews
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating admin dashboard: {str(e)}")
            raise BadRequestException(f"Failed to generate admin dashboard: {str(e)}")
    
    @staticmethod
    async def get_hr_dashboard() -> Dict[str, Any]:
        """Get dashboard for HR users (focus on recruitment)"""
        try:
            # Job Postings
            total_jobs = await Job.find().count()
            open_jobs = await Job.find(Job.status == JobStatus.OPEN).count()
            closed_jobs = await Job.find(Job.status == JobStatus.CLOSED).count()
            
            # Get jobs by department using aggregation (avoid loading Decimal128 fields)
            pipeline = [
                {
                    "$group": {
                        "_id": "$department",
                        "count": {"$sum": 1}
                    }
                }
            ]
            dept_results = await Job.aggregate(pipeline).to_list()
            jobs_by_department = {}
            for item in dept_results:
                dept_name = item["_id"] if item["_id"] else "Not Specified"
                jobs_by_department[dept_name] = item["count"]
            
            # Applications
            total_applications = await Application.find().count()
            pending_applications = await Application.find(
                Application.status == ApplicationStatus.UNDER_REVIEW
            ).count()
            shortlisted_applications = await Application.find(
                Application.status == ApplicationStatus.SHORTLISTED
            ).count()
            rejected_applications = await Application.find(
                Application.status == ApplicationStatus.REJECTED
            ).count()
            accepted_applications = await Application.find(
                Application.status == ApplicationStatus.OFFER_ACCEPTED
            ).count()
            
            # Recent applications (last 7 days)
            seven_days_ago = datetime.utcnow() - timedelta(days=7)
            recent_applications = await Application.find(
                GTE(Application.application_date, seven_days_ago)
            ).count()
            
            # Interviews
            total_interviews = await Interview.find().count()
            scheduled_interviews = await Interview.find(
                Interview.status == InterviewStatus.SCHEDULED
            ).count()
            completed_interviews = await Interview.find(
                Interview.status == InterviewStatus.COMPLETED
            ).count()
            cancelled_interviews = await Interview.find(
                Interview.status == InterviewStatus.CANCELLED
            ).count()
            
            # Today's interviews
            today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            tomorrow = today + timedelta(days=1)
            today_interviews = await Interview.find(
                And(
                    Interview.status == InterviewStatus.SCHEDULED,
                    GTE(Interview.scheduled_date, today),
                    LTE(Interview.scheduled_date, tomorrow)
                )
            ).count()
            
            # This week's interviews
            next_week = today + timedelta(days=7)
            week_interviews = await Interview.find(
                And(
                    Interview.status == InterviewStatus.SCHEDULED,
                    GTE(Interview.scheduled_date, today),
                    LTE(Interview.scheduled_date, next_week)
                )
            ).count()
            
            # Candidates
            total_candidates = await Candidate.find().count()
            
            # Recent candidates (last 30 days)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            recent_candidates = await Candidate.find(
                GTE(Candidate.created_at, thirty_days_ago)
            ).count()
            
            # New Employees (onboarded this month)
            current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            new_employees = await Employee.find(
                GTE(Employee.date_of_joining, current_month_start)
            ).count()
            
            # Offers (accepted applications)
            offers_sent = accepted_applications
            
            logger.info("Generated HR dashboard")
            
            return {
                "job_postings": {
                    "total": total_jobs,
                    "open": open_jobs,
                    "closed": closed_jobs,
                    "by_department": jobs_by_department
                },
                "applications": {
                    "total": total_applications,
                    "pending": pending_applications,
                    "shortlisted": shortlisted_applications,
                    "rejected": rejected_applications,
                    "accepted": accepted_applications,
                    "recent_7_days": recent_applications
                },
                "interviews": {
                    "total": total_interviews,
                    "scheduled": scheduled_interviews,
                    "completed": completed_interviews,
                    "cancelled": cancelled_interviews,
                    "today": today_interviews,
                    "this_week": week_interviews
                },
                "candidates": {
                    "total": total_candidates,
                    "recent_30_days": recent_candidates
                },
                "hiring_metrics": {
                    "offers_sent": offers_sent,
                    "new_employees_this_month": new_employees
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating HR dashboard: {str(e)}")
            raise BadRequestException(f"Failed to generate HR dashboard: {str(e)}")
    
    @staticmethod
    async def get_manager_dashboard(manager_id: str) -> Dict[str, Any]:
        """Get dashboard for manager users (focus on team management)"""
        try:
            # Verify manager exists
            manager = await Employee.get(manager_id)
            if not manager:
                raise NotFoundException(f"Manager not found with ID: {manager_id}")
            
            # Team Statistics
            team_members = await Employee.find(
                Employee.manager_id == PydanticObjectId(manager_id)
            ).to_list()
            
            total_team_size = len(team_members)
            active_team_members = len([e for e in team_members if e.status == EmploymentStatus.ACTIVE])
            
            # Team by department
            team_by_department = {}
            for emp in team_members:
                dept = emp.department
                team_by_department[dept] = team_by_department.get(dept, 0) + 1
            
            # Team Attendance (current month)
            current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            team_member_ids = [emp.id for emp in team_members]
            
            if team_member_ids:
                team_attendance = await Attendance.find(
                    And(
                        In(Attendance.employee_id, team_member_ids),
                        GTE(Attendance.date, current_month_start)
                    )
                ).to_list()
                
                present_days = len([a for a in team_attendance if a.status == AttendanceStatus.PRESENT])
                absent_days = len([a for a in team_attendance if a.status == AttendanceStatus.ABSENT])
                late_days = len([a for a in team_attendance if a.is_late])
                total_hours = sum([a.total_hours or Decimal(0) for a in team_attendance])
            else:
                present_days = 0
                absent_days = 0
                late_days = 0
                total_hours = Decimal(0)
            
            # Performance Reviews
            if team_member_ids:
                pending_reviews = await Performance.find(
                    And(
                        Performance.reviewer_id == PydanticObjectId(manager_id),
                        Performance.status == ReviewStatus.DRAFT
                    )
                ).count()
                
                submitted_reviews = await Performance.find(
                    And(
                        In(Performance.employee_id, team_member_ids),
                        Performance.status == ReviewStatus.IN_REVIEW
                    )
                ).count()
                
                completed_reviews = await Performance.find(
                    And(
                        In(Performance.employee_id, team_member_ids),
                        Performance.status == ReviewStatus.COMPLETED
                    )
                ).count()
                
                # Average team rating
                completed_review_records = await Performance.find(
                    And(
                        In(Performance.employee_id, team_member_ids),
                        Performance.status == ReviewStatus.COMPLETED
                    )
                ).to_list()
                
                if completed_review_records:
                    total_rating = sum([r.overall_rating for r in completed_review_records if r.overall_rating])
                    average_rating = total_rating / len(completed_review_records) if completed_review_records else 0
                else:
                    average_rating = 0
            else:
                pending_reviews = 0
                submitted_reviews = 0
                completed_reviews = 0
                average_rating = 0
            
            # Team Payroll (current month)
            current_month = datetime.utcnow().month
            current_year = datetime.utcnow().year
            
            if team_member_ids:
                team_payroll = await Payroll.find(
                    And(
                        In(Payroll.employee_id, team_member_ids),
                        Payroll.month == current_month,
                        Payroll.year == current_year
                    )
                ).to_list()
                
                total_team_payroll = sum([p.net_salary for p in team_payroll])
                processed_payroll = len([p for p in team_payroll if p.status != PayrollStatus.DRAFT])
            else:
                total_team_payroll = Decimal(0)
                processed_payroll = 0
            
            logger.info(f"Generated manager dashboard for {manager.employee_code}")
            
            return {
                "manager_info": {
                    "manager_id": manager.employee_code,
                    "manager_name": f"{manager.first_name} {manager.last_name}",
                    "department": manager.department
                },
                "team_stats": {
                    "total_team_size": total_team_size,
                    "active_members": active_team_members,
                    "by_department": team_by_department
                },
                "team_attendance": {
                    "present_days": present_days,
                    "absent_days": absent_days,
                    "late_days": late_days,
                    "total_hours": float(total_hours),
                    "month": current_month,
                    "year": current_year
                },
                "performance_reviews": {
                    "pending_reviews": pending_reviews,
                    "submitted_reviews": submitted_reviews,
                    "completed_reviews": completed_reviews,
                    "average_team_rating": round(average_rating, 2)
                },
                "team_payroll": {
                    "total_payroll": float(total_team_payroll),
                    "processed_count": processed_payroll,
                    "month": current_month,
                    "year": current_year
                }
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error generating manager dashboard: {str(e)}")
            raise BadRequestException(f"Failed to generate manager dashboard: {str(e)}")
    
    @staticmethod
    async def get_employee_dashboard(employee_id: str) -> Dict[str, Any]:
        """Get dashboard for employee users (personal view)"""
        try:
            # Verify employee exists - try employee_code first, then ObjectId
            employee = await Employee.find_one(Employee.employee_code == employee_id)
            if not employee:
                try:
                    employee = await Employee.get(PydanticObjectId(employee_id))
                except:
                    pass
            
            if not employee:
                raise NotFoundException(f"Employee not found with ID/code: {employee_id}")
            
            # Personal Info
            manager_name = None
            if employee.manager_id:
                manager = await Employee.get(employee.manager_id)
                manager_name = f"{manager.first_name} {manager.last_name}" if manager else None
            
            # Attendance Summary (current month)
            current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            attendance_records = await Attendance.find(
                And(
                    Attendance.employee_id == PydanticObjectId(employee_id),
                    GTE(Attendance.date, current_month_start)
                )
            ).to_list()
            
            present_days = len([a for a in attendance_records if a.status == AttendanceStatus.PRESENT])
            absent_days = len([a for a in attendance_records if a.status == AttendanceStatus.ABSENT])
            late_days = len([a for a in attendance_records if a.is_late])
            total_hours = sum([a.total_hours or Decimal(0) for a in attendance_records])
            
            # Calculate working days
            working_days = 0
            current_date = current_month_start.date()
            today = datetime.utcnow().date()
            while current_date <= today:
                if current_date.weekday() < 5:  # Monday to Friday
                    working_days += 1
                current_date += timedelta(days=1)
            
            attendance_percentage = (present_days / working_days * 100) if working_days > 0 else 0
            
            # Payroll Summary (last 3 months)
            current_month = datetime.utcnow().month
            current_year = datetime.utcnow().year
            
            payroll_records = await Payroll.find(
                Payroll.employee_id == PydanticObjectId(employee_id)
            ).sort(-Payroll.year, -Payroll.month).limit(3).to_list()
            
            payroll_history = []
            for payroll in payroll_records:
                payroll_history.append({
                    "month": payroll.month,
                    "year": payroll.year,
                    "net_salary": float(payroll.net_salary),
                    "status": payroll.status.value
                })
            
            # Current month payroll
            current_payroll = await Payroll.find_one(
                And(
                    Payroll.employee_id == PydanticObjectId(employee_id),
                    Payroll.month == current_month,
                    Payroll.year == current_year
                )
            )
            
            # Performance Reviews
            my_reviews = await Performance.find(
                Performance.employee_id == PydanticObjectId(employee_id)
            ).sort(-Performance.review_end_date).to_list()
            
            total_reviews = len(my_reviews)
            pending_acknowledgement = len([r for r in my_reviews if r.status == ReviewStatus.IN_REVIEW])
            completed_reviews = len([r for r in my_reviews if r.status == ReviewStatus.COMPLETED])
            
            # Latest review
            latest_review = my_reviews[0] if my_reviews else None
            latest_review_info = None
            
            if latest_review:
                latest_review_info = {
                    "review_id": str(latest_review.id),
                    "period_start": latest_review.review_start_date,
                    "period_end": latest_review.review_end_date,
                    "overall_rating": latest_review.overall_rating,
                    "status": latest_review.status.value
                }
            
            logger.info(f"Generated employee dashboard for {employee.employee_code}")
            
            return {
                "employee_info": {
                    "employee_id": employee.employee_code,
                    "name": f"{employee.first_name} {employee.last_name}",
                    "email": employee.email,
                    "department": employee.department,
                    "designation": employee.designation,
                    "manager": manager_name,
                    "date_of_joining": employee.date_of_joining,
                    "employment_type": employee.employment_type.value,
                    "status": employee.employment_status.value
                },
                "attendance": {
                    "present_days": present_days,
                    "absent_days": absent_days,
                    "late_days": late_days,
                    "total_hours": float(total_hours),
                    "working_days": working_days,
                    "attendance_percentage": round(attendance_percentage, 2),
                    "month": current_month,
                    "year": current_year
                },
                "payroll": {
                    "current_month": {
                        "month": current_month,
                        "year": current_year,
                        "net_salary": float(current_payroll.net_salary) if current_payroll else 0,
                        "status": current_payroll.status.value if current_payroll else "NOT_GENERATED"
                    },
                    "history": payroll_history
                },
                "performance": {
                    "total_reviews": total_reviews,
                    "pending_acknowledgement": pending_acknowledgement,
                    "completed_reviews": completed_reviews,
                    "latest_review": latest_review_info
                }
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error generating employee dashboard: {str(e)}")
            raise BadRequestException(f"Failed to generate employee dashboard: {str(e)}")
    
    @staticmethod
    async def get_candidate_dashboard(candidate_id: str) -> Dict[str, Any]:
        """Get dashboard for candidate users"""
        try:
            # Verify candidate exists
            candidate = await Candidate.get(candidate_id)
            if not candidate:
                raise NotFoundException(f"Candidate not found with ID: {candidate_id}")
            
            # Applications Summary
            all_applications = await Application.find(
                Application.candidate_id == PydanticObjectId(candidate_id)
            ).to_list()
            
            total_applications = len(all_applications)
            pending_applications = len([a for a in all_applications if a.status == ApplicationStatus.UNDER_REVIEW])
            shortlisted_applications = len([a for a in all_applications if a.status == ApplicationStatus.SHORTLISTED])
            rejected_applications = len([a for a in all_applications if a.status == ApplicationStatus.REJECTED])
            accepted_applications = len([a for a in all_applications if a.status == ApplicationStatus.OFFER_ACCEPTED])
            
            # Recent applications (last 30 days)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            recent_applications = len([
                a for a in all_applications 
                if a.application_date >= thirty_days_ago
            ])
            
            # Interviews
            application_ids = [app.id for app in all_applications]
            
            if application_ids:
                all_interviews = await Interview.find(
                    In(Interview.application_id, application_ids)
                ).to_list()
                
                total_interviews = len(all_interviews)
                scheduled_interviews = len([i for i in all_interviews if i.status == InterviewStatus.SCHEDULED])
                completed_interviews = len([i for i in all_interviews if i.status == InterviewStatus.COMPLETED])
                
                # Upcoming interviews (next 30 days)
                today = datetime.utcnow()
                next_month = today + timedelta(days=30)
                upcoming_interviews = [
                    i for i in all_interviews 
                    if i.status == InterviewStatus.SCHEDULED 
                    and today <= i.scheduled_date <= next_month
                ]
                
                # Get next interview
                next_interview = None
                if upcoming_interviews:
                    upcoming_interviews.sort(key=lambda x: x.scheduled_date)
                    next_interview_obj = upcoming_interviews[0]
                    
                    # Get job details
                    app = next((a for a in all_applications if a.id == next_interview_obj.application_id), None)
                    job = await Job.get(app.job_id) if app else None
                    
                    next_interview = {
                        "interview_id": str(next_interview_obj.id),
                        "scheduled_date": next_interview_obj.scheduled_date,
                        "interview_type": next_interview_obj.interview_type.value,
                        "job_title": job.job_title if job else "Unknown",
                        "location": next_interview_obj.location
                    }
            else:
                total_interviews = 0
                scheduled_interviews = 0
                completed_interviews = 0
                upcoming_interviews = []
                next_interview = None
            
            # Profile Completion
            profile_fields = [
                candidate.first_name,
                candidate.last_name,
                candidate.email,
                candidate.phone,
                candidate.current_location,
                candidate.linkedin_url,
                candidate.skills,
                candidate.total_experience_years
            ]
            
            filled_fields = sum([1 for field in profile_fields if field])
            profile_completion = (filled_fields / len(profile_fields)) * 100
            
            # Available Jobs
            available_jobs_count = await Job.find(Job.status == JobStatus.OPEN).count()
            
            logger.info(f"Generated candidate dashboard for {candidate.email}")
            
            return {
                "candidate_info": {
                    "name": f"{candidate.first_name} {candidate.last_name}",
                    "email": candidate.email,
                    "phone": candidate.phone,
                    "current_location": candidate.current_location,
                    "total_experience": candidate.total_experience_years,
                    "profile_completion": round(profile_completion, 2)
                },
                "applications": {
                    "total": total_applications,
                    "pending": pending_applications,
                    "shortlisted": shortlisted_applications,
                    "rejected": rejected_applications,
                    "accepted": accepted_applications,
                    "recent_30_days": recent_applications
                },
                "interviews": {
                    "total": total_interviews,
                    "scheduled": scheduled_interviews,
                    "completed": completed_interviews,
                    "upcoming_count": len(upcoming_interviews),
                    "next_interview": next_interview
                },
                "job_opportunities": {
                    "available_jobs": available_jobs_count
                }
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error generating candidate dashboard: {str(e)}")
            raise BadRequestException(f"Failed to generate candidate dashboard: {str(e)}")
