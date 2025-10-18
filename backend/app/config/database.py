"""
Database Configuration
MongoDB connection and initialization
"""

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.config.settings import settings
from loguru import logger
import sys
from typing import Optional

# Configure logger
logger.remove()
logger.add(sys.stdout, level=settings.LOG_LEVEL)


class Database:
    """Database connection manager"""
    client: Optional[AsyncIOMotorClient] = None
    
    @classmethod
    async def connect_db(cls):
        """Connect to MongoDB"""
        try:
            cls.client = AsyncIOMotorClient(
                settings.MONGO_URI,
                minPoolSize=settings.MONGO_MIN_POOL_SIZE,
                maxPoolSize=settings.MONGO_MAX_POOL_SIZE
            )
            
            # Import all models
            from app.models.user import User
            from app.models.employee import Employee
            from app.models.attendance import Attendance
            from app.models.payroll import Payroll
            from app.models.performance import Performance
            from app.models.job import Job
            from app.models.candidate import Candidate
            from app.models.resume import Resume
            from app.models.application import Application
            from app.models.interview import Interview
            from app.models.job_screening_config import JobScreeningConfig
            from app.models.resume_screening_result import ResumeScreeningResult
            
            # Initialize Beanie with all models
            await init_beanie(
                database=cls.client[settings.MONGO_DB],  # type: ignore
                document_models=[
                    User,
                    Employee,
                    Attendance,
                    Payroll,
                    Performance,
                    Job,
                    Candidate,
                    Resume,
                    Application,
                    Interview,
                    JobScreeningConfig,
                    ResumeScreeningResult
                ]
            )
            
            logger.info(f"Connected to MongoDB: {settings.MONGO_DB}")
            
        except Exception as e:
            logger.error(f"MongoDB connection failed: {str(e)}")
            raise e
    
    @classmethod
    async def close_db(cls):
        """Close MongoDB connection"""
        if cls.client:
            cls.client.close()
            logger.info("MongoDB connection closed")


# Database instance
db = Database()
