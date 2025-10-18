"""
Authentication Controller
Handles user registration, login, token management, and password operations
"""

from typing import Optional
from datetime import datetime, timedelta
from beanie import PydanticObjectId

from app.models.user import User, UserRole
from app.schemas.user_schemas import (
    UserCreate,
    UserUpdate,
    LoginRequest,
    LoginResponse,
    TokenResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserResponse,
)
from app.utils.password import hash_password, verify_password
from app.utils.jwt import create_access_token, create_refresh_token, verify_token
from app.utils.exceptions import (
    UnauthorizedException,
    ConflictException,
    NotFoundException,
    BadRequestException,
)
from loguru import logger


class AuthController:
    """Controller for authentication operations"""
    
    @staticmethod
    async def register(user_data: UserCreate) -> User:
        """
        Register a new user
        
        Args:
            user_data: User registration data
            
        Returns:
            User: Created user object
            
        Raises:
            ConflictException: If email already exists
        """
        # Check if user already exists
        existing_user = await User.find_one(User.email == user_data.email)
        if existing_user:
            raise ConflictException(detail="Email already registered")
        
        # Hash password
        password_hash = hash_password(user_data.password)
        
        # Create user object
        user = User(
            email=user_data.email,
            password_hash=password_hash,
            role=user_data.role,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            is_active=True,
            created_at=datetime.utcnow(),
        )
        
        # Save to database
        await user.insert()
        
        logger.info(f"User registered: {user.email} with role {user.role}")
        return user
    
    @staticmethod
    async def login(login_data: LoginRequest) -> LoginResponse:
        """
        Authenticate user and generate tokens
        
        Args:
            login_data: Login credentials
            
        Returns:
            LoginResponse: Access token, refresh token, and user info
            
        Raises:
            UnauthorizedException: If credentials are invalid
        """
        # Find user by email
        user = await User.find_one(User.email == login_data.email)
        if not user:
            raise UnauthorizedException(detail="Invalid email or password")
        
        # Verify password
        if not verify_password(login_data.password, user.password_hash):
            raise UnauthorizedException(detail="Invalid email or password")
        
        # Check if user is active
        if not user.is_active:
            raise UnauthorizedException(detail="Account is deactivated")
        
        # Generate tokens
        token_data = {"sub": str(user.id), "email": user.email, "role": user.role.value}
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        # Convert user to response schema
        user_response = UserResponse(
            id=str(user.id),
            email=user.email,
            role=user.role,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            is_active=user.is_active,
            profile_picture=user.profile_picture,
            employee_id=str(user.employee_id) if user.employee_id else None,
            candidate_id=str(user.candidate_id) if user.candidate_id else None,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
        
        logger.info(f"User logged in: {user.email}")
        
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            user=user_response,
        )
    
    @staticmethod
    async def refresh_access_token(refresh_token: str) -> TokenResponse:
        """
        Generate new access token from refresh token
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            TokenResponse: New access token
            
        Raises:
            UnauthorizedException: If refresh token is invalid
        """
        # Verify refresh token
        payload = verify_token(refresh_token)
        if not payload:
            raise UnauthorizedException(detail="Invalid or expired refresh token")
        
        # Check token type
        if payload.get("type") != "refresh":
            raise UnauthorizedException(detail="Invalid token type")
        
        # Verify user still exists and is active
        user_id = payload.get("sub")
        user = await User.get(PydanticObjectId(user_id))
        if not user or not user.is_active:
            raise UnauthorizedException(detail="User not found or inactive")
        
        # Generate new access token
        token_data = {"sub": str(user.id), "email": user.email, "role": user.role.value}
        access_token = create_access_token(token_data)
        
        return TokenResponse(access_token=access_token, token_type="bearer")
    
    @staticmethod
    async def logout(user_id: str) -> bool:
        """
        Logout user (placeholder for token blacklisting)
        
        Args:
            user_id: User ID
            
        Returns:
            bool: Success status
        """
        # In a production system, you would:
        # 1. Add token to blacklist/Redis
        # 2. Clear any session data
        # 3. Log the logout event
        
        logger.info(f"User logged out: {user_id}")
        return True
    
    @staticmethod
    async def change_password(user_id: str, password_data: ChangePasswordRequest) -> bool:
        """
        Change user password
        
        Args:
            user_id: User ID
            password_data: Old and new password
            
        Returns:
            bool: Success status
            
        Raises:
            NotFoundException: If user not found
            UnauthorizedException: If old password is incorrect
        """
        # Get user
        user = await User.get(PydanticObjectId(user_id))
        if not user:
            raise NotFoundException(detail="User")
        
        # Verify old password
        if not verify_password(password_data.old_password, user.password_hash):
            raise UnauthorizedException(detail="Current password is incorrect")
        
        # Check if new password is different
        if password_data.old_password == password_data.new_password:
            raise BadRequestException(detail="New password must be different from current password")
        
        # Hash and update password
        user.password_hash = hash_password(password_data.new_password)
        user.updated_at = datetime.utcnow()
        await user.save()
        
        logger.info(f"Password changed for user: {user.email}")
        return True
    
    @staticmethod
    async def forgot_password(email_data: ForgotPasswordRequest) -> bool:
        """
        Initiate password reset process
        
        Args:
            email_data: User email
            
        Returns:
            bool: Success status (always True for security)
        """
        # Find user
        user = await User.find_one(User.email == email_data.email)
        
        if user:
            # Generate reset token (valid for 1 hour)
            token_data = {
                "sub": str(user.id),
                "email": user.email,
                "type": "password_reset"
            }
            reset_token = create_access_token(token_data, expires_delta=timedelta(hours=1))
            
            # In production:
            # 1. Store token in Redis with expiry
            # 2. Send email with reset link
            # 3. Log the request
            
            logger.info(f"Password reset requested for: {user.email}")
            # TODO: Send email with reset_token
        
        # Always return True (don't reveal if email exists)
        return True
    
    @staticmethod
    async def reset_password(reset_data: ResetPasswordRequest) -> bool:
        """
        Reset password using reset token
        
        Args:
            reset_data: Reset token and new password
            
        Returns:
            bool: Success status
            
        Raises:
            UnauthorizedException: If token is invalid
            NotFoundException: If user not found
        """
        # Verify reset token
        payload = verify_token(reset_data.token)
        if not payload:
            raise UnauthorizedException(detail="Invalid or expired reset token")
        
        # Check token type
        if payload.get("type") != "password_reset":
            raise UnauthorizedException(detail="Invalid token type")
        
        # Get user
        user_id = payload.get("sub")
        user = await User.get(PydanticObjectId(user_id))
        if not user:
            raise NotFoundException(detail="User")
        
        # Update password
        user.password_hash = hash_password(reset_data.new_password)
        user.updated_at = datetime.utcnow()
        await user.save()
        
        # In production: Invalidate the reset token in Redis
        
        logger.info(f"Password reset completed for: {user.email}")
        return True
    
    @staticmethod
    async def get_current_user_info(user_id: str) -> UserResponse:
        """
        Get current user information
        
        Args:
            user_id: User ID
            
        Returns:
            UserResponse: User information
            
        Raises:
            NotFoundException: If user not found
        """
        user = await User.get(PydanticObjectId(user_id))
        if not user:
            raise NotFoundException(detail="User")
        
        return UserResponse(
            id=str(user.id),
            email=user.email,
            role=user.role,
            first_name=user.first_name,
            last_name=user.last_name,
            phone=user.phone,
            is_active=user.is_active,
            profile_picture=user.profile_picture,
            employee_id=str(user.employee_id) if user.employee_id else None,
            candidate_id=str(user.candidate_id) if user.candidate_id else None,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
    
    @staticmethod
    async def update_user_profile(user_id: str, update_data: UserUpdate) -> User:
        """
        Update user profile information
        
        Args:
            user_id: User ID
            update_data: Profile update data
            
        Returns:
            User: Updated user object
            
        Raises:
            NotFoundException: If user not found
        """
        user = await User.get(PydanticObjectId(user_id))
        if not user:
            raise NotFoundException(detail="User")
        
        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        await user.save()
        
        logger.info(f"User profile updated: {user.email}")
        return user
