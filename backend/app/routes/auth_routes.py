"""
Authentication Routes
Handles user authentication, registration, and password management
"""

from fastapi import APIRouter, Depends, status
from typing import Annotated

from ..controllers.auth_controller import AuthController
from ..schemas.user_schemas import (
    UserCreate,
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    UserResponse,
    UserUpdate
)
from ..middleware.auth import get_current_user
from ..models.user import User
from ..utils.responses import success_response

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with email and password"
)
async def register(request: UserCreate):
    """
    Register a new user.
    
    - **email**: Valid email address (unique)
    - **password**: Strong password (min 8 characters, with uppercase, lowercase, number, special char)
    - **full_name**: User's full name
    - **role**: User role (admin, hr, manager, employee, candidate)
    """
    user = await AuthController.register(request)
    return success_response(
        data=user.model_dump(),
        message="User registered successfully"
    )


@router.post(
    "/login",
    response_model=dict,
    summary="User login",
    description="Authenticate user and return access and refresh tokens"
)
async def login(request: LoginRequest):
    """
    Login with email and password.
    
    Returns:
    - **access_token**: JWT token for API authentication (expires in 30 minutes)
    - **refresh_token**: JWT token for refreshing access token (expires in 7 days)
    - **token_type**: Bearer
    - **user**: User information
    """
    result = await AuthController.login(request)
    return success_response(
        data=result,
        message="Login successful"
    )


@router.post(
    "/refresh",
    response_model=dict,
    summary="Refresh access token",
    description="Get a new access token using refresh token"
)
async def refresh_token(request: RefreshTokenRequest):
    """
    Refresh access token using refresh token.
    
    Returns new access token that expires in 30 minutes.
    """
    result = await AuthController.refresh_access_token(request.refresh_token)
    return success_response(
        data=result,
        message="Token refreshed successfully"
    )


@router.post(
    "/logout",
    response_model=dict,
    summary="User logout",
    description="Logout current user (invalidate tokens)"
)
async def logout(current_user: Annotated[User, Depends(get_current_user)]):
    """
    Logout current user.
    
    Note: Currently a placeholder. Token blacklisting can be implemented here.
    """
    result = await AuthController.logout(str(current_user.id))
    return success_response(
        data=result,
        message="Logout successful"
    )


@router.post(
    "/change-password",
    response_model=dict,
    summary="Change password",
    description="Change password for authenticated user"
)
async def change_password(
    request: ChangePasswordRequest,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Change password for current user.
    
    - **old_password**: Current password
    - **new_password**: New password (must be different from old password)
    """
    await AuthController.change_password(str(current_user.id), request)
    return success_response(
        message="Password changed successfully"
    )


@router.post(
    "/forgot-password",
    response_model=dict,
    summary="Forgot password",
    description="Request password reset token"
)
async def forgot_password(request: ForgotPasswordRequest):
    """
    Request password reset.
    
    Sends password reset token (valid for 1 hour).
    """
    await AuthController.forgot_password(request)
    return success_response(
        message="Password reset instructions sent to email"
    )


@router.post(
    "/reset-password",
    response_model=dict,
    summary="Reset password",
    description="Reset password using reset token"
)
async def reset_password(request: ResetPasswordRequest):
    """
    Reset password using reset token.
    
    - **token**: Password reset token (from email)
    - **new_password**: New password
    """
    await AuthController.reset_password(request)
    return success_response(
        message="Password reset successfully"
    )


@router.get(
    "/me",
    response_model=dict,
    summary="Get current user",
    description="Get authenticated user information"
)
async def get_current_user_info(
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Get current authenticated user information.
    """
    user = await AuthController.get_current_user_info(str(current_user.id))
    return success_response(
        data=user.model_dump(),
        message="User information retrieved successfully"
    )


@router.put(
    "/me",
    response_model=dict,
    summary="Update user profile",
    description="Update authenticated user profile"
)
async def update_profile(
    request: UserUpdate,
    current_user: Annotated[User, Depends(get_current_user)]
):
    """
    Update current user profile.
    
    - **full_name**: Updated full name
    - **email**: Updated email (must be unique)
    """
    user = await AuthController.update_user_profile(str(current_user.id), request)
    return success_response(
        data=user.model_dump(),
        message="Profile updated successfully"
    )
