"""Routes package"""

from .auth_routes import router as auth_router
from .employee_routes import router as employee_router
from .attendance_routes import router as attendance_router
from .payroll_routes import router as payroll_router
from .performance_routes import router as performance_router
from .hr_routes import router as hr_router
from .manager_routes import router as manager_router
from .candidate_routes import router as candidate_router
from .dashboard_routes import router as dashboard_router
from .upload_routes import router as upload_router
from .resume_screening_routes import router as resume_screening_router

__all__ = [
    "auth_router",
    "employee_router",
    "attendance_router",
    "payroll_router",
    "performance_router",
    "hr_router",
    "manager_router",
    "candidate_router",
    "dashboard_router",
    "upload_router",
    "resume_screening_router",
]


