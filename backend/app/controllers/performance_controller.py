"""
Performance Review Controller
Handles business logic for performance reviews, goals, and ratings
"""

from datetime import datetime
from typing import List, Optional
from decimal import Decimal

from beanie import PydanticObjectId
from beanie.operators import And, In, GTE, LTE
from loguru import logger

from ..models.performance import Performance, ReviewStatus, PerformanceRating
from ..models.employee import Employee
from ..models.user import User
from ..schemas.performance_schemas import (
    PerformanceCreate,
    PerformanceUpdate,
    PerformanceResponse,
    PerformanceListResponse,
    PerformanceGoal,
    PerformanceGoal,
    PerformanceUpdate
)
from ..schemas.common_schemas import PaginationParams, PaginationMeta, PaginatedResponse
from ..utils.exceptions import NotFoundException, ConflictException, BadRequestException


class PerformanceController:
    """Controller for performance review operations"""
    
    @staticmethod
    def _build_performance_response(performance: Performance, original_request: Optional[PerformanceCreate] = None) -> PerformanceResponse:
        """Helper method to build performance response from model"""
        # Build the response directly using Pydantic model
        return PerformanceResponse(
            id=str(performance.id),
            employee_id=str(performance.employee_id),
            employee_name=performance.employee_name,
            reviewer_id=str(performance.reviewer_id),
            reviewer_name=performance.reviewer_name,
            review_period=performance.review_period,
            review_date=performance.review_date,
            period_start_date=performance.review_start_date,
            period_end_date=performance.review_end_date,
            
            # Use original request data if available, otherwise defaults
            quality_of_work=original_request.quality_of_work if original_request else 3,
            productivity=original_request.productivity if original_request else 3,
            communication=original_request.communication if original_request else 3,
            teamwork=original_request.teamwork if original_request else 3,
            initiative=original_request.initiative if original_request else 3,
            attendance_punctuality=original_request.attendance_punctuality if original_request else 3,
            technical_skills=original_request.technical_skills if original_request else 3,
            
            average_rating=Decimal(str(performance.overall_rating)),
            overall_rating=performance.performance_category,
            
            goals=original_request.goals if original_request else None,
            achievements=performance.achievements if performance.achievements else None,
            strengths=performance.strengths if performance.strengths else None,
            areas_for_improvement=performance.areas_for_improvement if performance.areas_for_improvement else None,
            training_needs=performance.training_recommendations if hasattr(performance, 'training_recommendations') and performance.training_recommendations else None,
            comments=performance.reviewer_comments,
            action_items=[item if isinstance(item, str) else item.get('action', '') for item in (performance.action_items or [])] if performance.action_items else None,
            next_review_date=None,
            
            employee_acknowledged=performance.is_acknowledged,
            employee_acknowledged_at=performance.acknowledged_at,
            employee_comments=performance.employee_comments,
            
            created_at=performance.created_at,
            updated_at=performance.updated_at
        )
    
    @staticmethod
    async def create_review(request: PerformanceCreate, reviewer_id: str) -> PerformanceResponse:
        """Create a new performance review"""
        try:
            # Verify employee exists - lookup by employee_code
            employee = await Employee.find_one(Employee.employee_code == request.employee_id)
            if not employee:
                raise NotFoundException(f"Employee not found with code: {request.employee_id}")
            
            # Check for existing review for same period
            existing = await Performance.find_one(
                And(
                    Performance.employee_id == employee.id,
                    Performance.review_start_date == request.period_start_date,
                    Performance.review_end_date == request.period_end_date
                )
            )
            
            if existing:
                raise ConflictException(
                    f"Performance review already exists for period {request.period_start_date} to {request.period_end_date}"
                )
            
            # Create performance review - map schema fields to model fields
            performance_data = request.model_dump(exclude={'period_start_date', 'period_end_date', 'action_items'})
            performance_data["employee_id"] = str(employee.id)
            performance_data["employee_name"] = f"{employee.first_name} {employee.last_name}"
            performance_data["employee_code"] = employee.employee_code
            performance_data["reviewer_id"] = reviewer_id
            performance_data["review_start_date"] = request.period_start_date
            performance_data["review_end_date"] = request.period_end_date
            
            # Map rating fields from schema to model
            performance_data["technical_skills_rating"] = request.technical_skills
            performance_data["communication_rating"] = request.communication
            performance_data["teamwork_rating"] = request.teamwork
            
            # Calculate overall rating as average
            ratings = [
                request.quality_of_work,
                request.productivity,
                request.communication,
                request.teamwork,
                request.initiative,
                request.attendance_punctuality,
                request.technical_skills
            ]
            performance_data["overall_rating"] = sum(ratings) / len(ratings)
            
            # Determine performance category based on overall rating
            avg_rating = performance_data["overall_rating"]
            if avg_rating >= 4.5:
                performance_data["performance_category"] = PerformanceRating.OUTSTANDING
            elif avg_rating >= 3.5:
                performance_data["performance_category"] = PerformanceRating.EXCEEDS_EXPECTATIONS
            elif avg_rating >= 2.5:
                performance_data["performance_category"] = PerformanceRating.MEETS_EXPECTATIONS
            elif avg_rating >= 1.5:
                performance_data["performance_category"] = PerformanceRating.NEEDS_IMPROVEMENT
            else:
                performance_data["performance_category"] = PerformanceRating.UNSATISFACTORY
            
            # Map other fields
            if request.comments:
                performance_data["reviewer_comments"] = request.comments
            if request.training_needs:
                performance_data["training_recommendations"] = request.training_needs
            if request.goals:
                performance_data["goals_set"] = [goal.title for goal in request.goals]
            if request.action_items:
                # Convert string action items to dict format
                performance_data["action_items"] = [{"action": item, "deadline": ""} for item in request.action_items]
            
            # Get reviewer name
            try:
                reviewer = await Employee.get(PydanticObjectId(reviewer_id))
                performance_data["reviewer_name"] = f"{reviewer.first_name} {reviewer.last_name}" if reviewer else "Unknown"
            except:
                performance_data["reviewer_name"] = "Unknown"
            
            performance = Performance(**performance_data)
            await performance.insert()
            
            logger.info(f"Performance review created for employee {employee.employee_code} by reviewer {reviewer_id}")
            
            # Build response using helper
            return PerformanceController._build_performance_response(performance, request)
            
        except (NotFoundException, ConflictException):
            raise
        except Exception as e:
            logger.error(f"Error creating performance review: {str(e)}")
            raise BadRequestException(f"Failed to create performance review: {str(e)}")
    
    @staticmethod
    async def update_review(
        review_id: str, 
        request: PerformanceUpdate,
        user_id: str
    ) -> PerformanceResponse:
        """Update a performance review"""
        try:
            performance = await Performance.get(review_id)
            if not performance:
                raise NotFoundException(f"Performance review not found with ID: {review_id}")
            
            # Don't allow updating completed reviews
            if performance.status == ReviewStatus.COMPLETED:
                raise BadRequestException("Cannot update completed performance reviews")
            
            # Update fields
            update_data = request.model_dump(exclude_unset=True)
            
            for field, value in update_data.items():
                setattr(performance, field, value)
            
            performance.updated_at = datetime.utcnow()
            await performance.save()
            
            logger.info(f"Performance review {review_id} updated by user {user_id}")
            
            # Build response using helper
            return PerformanceController._build_performance_response(performance)
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error updating performance review: {str(e)}")
            raise BadRequestException(f"Failed to update performance review: {str(e)}")
    
    @staticmethod
    async def submit_review(review_id: str, reviewer_id: str) -> PerformanceResponse:
        """Submit a performance review (mark as IN_REVIEW)"""
        try:
            performance = await Performance.get(review_id)
            if not performance:
                raise NotFoundException(f"Performance review not found with ID: {review_id}")
            
            # Verify reviewer
            if str(performance.reviewer_id) != reviewer_id:
                raise BadRequestException("Only the reviewer can submit this review")
            
            # Check if already submitted
            if performance.status != ReviewStatus.DRAFT:
                raise BadRequestException(f"Review is already {performance.status.value}")
            
            # Validate required fields
            if not performance.technical_skills_rating or not performance.overall_rating:
                raise BadRequestException("All required ratings must be provided before submission")
            
            performance.status = ReviewStatus.IN_REVIEW
            performance.updated_at = datetime.utcnow()
            await performance.save()
            
            logger.info(f"Performance review {review_id} submitted for review")
            
            # Build response using helper
            return PerformanceController._build_performance_response(performance)
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error submitting performance review: {str(e)}")
            raise BadRequestException(f"Failed to submit performance review: {str(e)}")
    
    @staticmethod
    async def acknowledge_review(review_id: str, employee_id: str) -> PerformanceResponse:
        """Employee acknowledges review (mark as COMPLETED)"""
        try:
            performance = await Performance.get(review_id)
            if not performance:
                raise NotFoundException(f"Performance review not found with ID: {review_id}")
            
            # Verify employee
            if str(performance.employee_id) != employee_id:
                raise BadRequestException("Only the employee can acknowledge this review")
            
            # Check status
            if performance.status != ReviewStatus.IN_REVIEW:
                raise BadRequestException("Review must be in IN_REVIEW status to acknowledge")
            
            performance.status = ReviewStatus.COMPLETED
            performance.acknowledgement_date = datetime.utcnow()
            performance.updated_at = datetime.utcnow()
            await performance.save()
            
            logger.info(f"Performance review {review_id} acknowledged by employee {employee_id}")
            
            # Get employee name
            employee = await Employee.get(performance.employee_id)
            # Build response using helper
            return PerformanceController._build_performance_response(performance)
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error acknowledging performance review: {str(e)}")
            raise BadRequestException(f"Failed to acknowledge performance review: {str(e)}")
    
    @staticmethod
    async def get_review(review_id: str) -> PerformanceResponse:
        """Get performance review by ID"""
        try:
            performance = await Performance.get(review_id)
            if not performance:
                raise NotFoundException(f"Performance review not found with ID: {review_id}")
            
            # Build response using helper
            return PerformanceController._build_performance_response(performance)
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching performance review: {str(e)}")
            raise BadRequestException(f"Failed to fetch performance review: {str(e)}")
    
    @staticmethod
    async def get_employee_reviews(
        employee_id: str,
        pagination: PaginationParams
    ) -> dict:
        """Get all performance reviews for an employee"""
        try:
            # Verify employee exists - try employee_code first, then ObjectId
            employee = await Employee.find_one(Employee.employee_code == employee_id)
            if not employee:
                # Try as ObjectId
                try:
                    employee = await Employee.get(PydanticObjectId(employee_id))
                except:
                    pass
            
            if not employee:
                raise NotFoundException(f"Employee not found with ID/code: {employee_id}")
            
            # Build query using employee's ObjectId
            query = Performance.find(Performance.employee_id == employee.id)
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            reviews = await query.sort(-Performance.review_end_date).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to simplified list response items - return plain dicts
            review_responses = []
            for review in reviews:
                review_responses.append({
                    "id": str(review.id),
                    "employee_id": str(review.employee_id),
                    "employee_name": review.employee_name or "Unknown",
                    "reviewer_name": review.reviewer_name or "Unknown",
                    "review_period": review.review_period.value,
                    "review_date": review.review_date.isoformat() if review.review_date else None,
                    "overall_rating": review.performance_category.value,
                    "average_rating": float(review.overall_rating),
                    "employee_acknowledged": review.is_acknowledged
                })
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            
            logger.info(f"Retrieved {len(review_responses)} reviews for employee {employee.employee_code}")
            
            return {
                "data": review_responses,
                "meta": {
                    "page": pagination.page,
                    "page_size": pagination.page_size,
                    "total": total,
                    "total_pages": total_pages,
                    "has_next": pagination.page < total_pages,
                    "has_previous": pagination.page > 1
                },
                "message": "Performance reviews retrieved successfully"
            }
            
        except NotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error fetching employee reviews: {str(e)}")
            raise BadRequestException(f"Failed to fetch employee reviews: {str(e)}")
    
    @staticmethod
    async def list_reviews(
        pagination: PaginationParams,
        status: Optional[ReviewStatus] = None,
        reviewer_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> dict:
        """List performance reviews with filters"""
        try:
            # Build query filters
            filters = []
            
            if status:
                filters.append(Performance.status == status)
            
            if reviewer_id:
                filters.append(Performance.reviewer_id == PydanticObjectId(reviewer_id))
            
            if start_date:
                filters.append(Performance.review_start_date >= start_date)
            
            if end_date:
                filters.append(Performance.review_end_date <= end_date)
            
            # Build query
            if filters:
                query = Performance.find(And(*filters))
            else:
                query = Performance.find()
            
            # Get total count
            total = await query.count()
            
            # Apply pagination and sorting
            reviews = await query.sort(-Performance.review_end_date).skip(
                (pagination.page - 1) * pagination.page_size
            ).limit(pagination.page_size).to_list()
            
            # Convert to simplified list response items - return plain dicts
            review_responses = []
            for review in reviews:
                review_responses.append({
                    "id": str(review.id),
                    "employee_id": str(review.employee_id),
                    "employee_name": review.employee_name or "Unknown",
                    "reviewer_name": review.reviewer_name or "Unknown",
                    "review_period": review.review_period.value,
                    "review_date": review.review_date.isoformat() if review.review_date else None,
                    "overall_rating": review.performance_category.value,
                    "average_rating": float(review.overall_rating),
                    "employee_acknowledged": review.is_acknowledged
                })
            
            total_pages = (total + pagination.page_size - 1) // pagination.page_size
            
            logger.info(f"Retrieved {len(review_responses)} performance reviews")
            
            return {
                "data": review_responses,
                "meta": {
                    "page": pagination.page,
                    "page_size": pagination.page_size,
                    "total": total,
                    "total_pages": total_pages,
                    "has_next": pagination.page < total_pages,
                    "has_previous": pagination.page > 1
                },
                "message": "Performance reviews retrieved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error listing performance reviews: {str(e)}")
            raise BadRequestException(f"Failed to list performance reviews: {str(e)}")
    
    @staticmethod
    async def add_goal(review_id: str, goal: PerformanceGoal) -> PerformanceResponse:
        """Add a goal to a performance review"""
        try:
            performance = await Performance.get(review_id)
            if not performance:
                raise NotFoundException(f"Performance review not found with ID: {review_id}")
            
            # Don't allow adding goals to completed reviews
            if performance.status == ReviewStatus.COMPLETED:
                raise BadRequestException("Cannot add goals to completed reviews")
            
            # Add goal
            from ..models.performance import Goal
            new_goal = Goal(**goal.model_dump())
            performance.goals.append(new_goal)
            
            performance.updated_at = datetime.utcnow()
            await performance.save()
            
            logger.info(f"Goal added to performance review {review_id}")
            
            # Get employee name
            employee = await Employee.get(performance.employee_id)
            employee_name = f"{employee.first_name} {employee.last_name}" if employee else "Unknown"
            
            # Build response using helper
            return PerformanceController._build_performance_response(performance)
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error adding goal: {str(e)}")
            raise BadRequestException(f"Failed to add goal: {str(e)}")
    
    @staticmethod
    async def delete_review(review_id: str) -> dict:
        """Delete a performance review"""
        try:
            performance = await Performance.get(review_id)
            if not performance:
                raise NotFoundException(f"Performance review not found with ID: {review_id}")
            
            # Don't allow deleting completed reviews
            if performance.status == ReviewStatus.COMPLETED:
                raise BadRequestException("Cannot delete completed performance reviews")
            
            await performance.delete()
            
            logger.info(f"Performance review {review_id} deleted")
            
            return {"message": "Performance review deleted successfully"}
            
        except (NotFoundException, BadRequestException):
            raise
        except Exception as e:
            logger.error(f"Error deleting performance review: {str(e)}")
            raise BadRequestException(f"Failed to delete performance review: {str(e)}")
