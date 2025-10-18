"""
Test Configuration
Pytest configuration and fixtures
"""

import pytest
import asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import app
from app.config.settings import settings
from app.models import (
    User, Employee, Candidate, Job, Application,
    Interview, Resume, Attendance, Payroll, Performance, AIModelLog
)


# Test database settings
TEST_DB_NAME = "fwc_hrms_test"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_client() -> AsyncGenerator:
    """Create a test database client."""
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    
    # Initialize Beanie with test database
    await init_beanie(
        database=client[TEST_DB_NAME],
        document_models=[
            User, Employee, Candidate, Job, Application,
            Interview, Resume, Attendance, Payroll, Performance, AIModelLog
        ]
    )
    
    yield client
    
    # Cleanup: Drop test database
    await client.drop_database(TEST_DB_NAME)
    client.close()


@pytest.fixture(scope="function")
async def client(db_client) -> AsyncGenerator:
    """Create a test client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture(scope="function")
async def test_user(db_client) -> User:
    """Create a test user."""
    from app.utils.password import hash_password
    from app.models.user import UserRole
    
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash=hash_password("TestPassword123!"),
        full_name="Test User",
        role=UserRole.EMPLOYEE,
        is_active=True
    )
    await user.insert()
    return user


@pytest.fixture(scope="function")
async def test_admin(db_client) -> User:
    """Create a test admin user."""
    from app.utils.password import hash_password
    from app.models.user import UserRole
    
    admin = User(
        email="admin@example.com",
        username="admin",
        password_hash=hash_password("AdminPassword123!"),
        full_name="Admin User",
        role=UserRole.ADMIN,
        is_active=True
    )
    await admin.insert()
    return admin


@pytest.fixture(scope="function")
async def test_hr(db_client) -> User:
    """Create a test HR user."""
    from app.utils.password import hash_password
    from app.models.user import UserRole
    
    hr = User(
        email="hr@example.com",
        username="hruser",
        password_hash=hash_password("HRPassword123!"),
        full_name="HR User",
        role=UserRole.HR,
        is_active=True
    )
    await hr.insert()
    return hr


@pytest.fixture(scope="function")
async def auth_token(client: AsyncClient, test_user: User) -> str:
    """Get authentication token for test user."""
    response = await client.post(
        "/api/auth/login",
        json={
            "username": "testuser",
            "password": "TestPassword123!"
        }
    )
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


@pytest.fixture(scope="function")
async def admin_token(client: AsyncClient, test_admin: User) -> str:
    """Get authentication token for admin user."""
    response = await client.post(
        "/api/auth/login",
        json={
            "username": "admin",
            "password": "AdminPassword123!"
        }
    )
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


@pytest.fixture(scope="function")
async def hr_token(client: AsyncClient, test_hr: User) -> str:
    """Get authentication token for HR user."""
    response = await client.post(
        "/api/auth/login",
        json={
            "username": "hruser",
            "password": "HRPassword123!"
        }
    )
    assert response.status_code == 200
    return response.json()["data"]["access_token"]


@pytest.fixture(scope="function")
async def test_employee(db_client, test_user: User) -> Employee:
    """Create a test employee."""
    from app.models.employee import EmploymentStatus
    from datetime import date
    
    employee = Employee(
        user_id=test_user.id,
        employee_id="EMP001",
        first_name="Test",
        last_name="Employee",
        email="test@example.com",
        phone="+1234567890",
        date_of_birth=date(1990, 1, 1),
        hire_date=date(2020, 1, 1),
        department="IT",
        position="Developer",
        employment_status=EmploymentStatus.ACTIVE,
        base_salary=60000.0
    )
    await employee.insert()
    return employee


@pytest.fixture(scope="function")
async def test_candidate(db_client) -> Candidate:
    """Create a test candidate."""
    from app.models.candidate import CandidateStatus
    
    candidate = Candidate(
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="+1234567890",
        status=CandidateStatus.NEW,
        skills=["Python", "FastAPI", "MongoDB"]
    )
    await candidate.insert()
    return candidate


@pytest.fixture(scope="function")
async def test_job(db_client) -> Job:
    """Create a test job."""
    from app.models.job import JobStatus, JobType
    from datetime import date, timedelta
    
    job = Job(
        title="Senior Python Developer",
        department="IT",
        location="Remote",
        job_type=JobType.FULL_TIME,
        description="Looking for experienced Python developer",
        requirements=["5+ years Python", "FastAPI experience"],
        salary_range_min=80000.0,
        salary_range_max=120000.0,
        status=JobStatus.OPEN,
        posted_date=date.today(),
        closing_date=date.today() + timedelta(days=30)
    )
    await job.insert()
    return job
