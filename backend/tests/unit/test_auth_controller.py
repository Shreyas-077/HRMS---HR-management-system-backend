"""
Unit Tests for Authentication Controller
Tests user authentication, registration, and token management
"""

import pytest
from datetime import datetime

from app.controllers.auth_controller import AuthController
from app.utils.exceptions import UnauthorizedException, BadRequestException
from app.models.user import User, UserRole


class TestAuthController:
    """Test cases for AuthController"""
    
    @pytest.mark.asyncio
    async def test_register_user_success(self, db_client):
        """Test successful user registration"""
        user_data = {
            "email": "newuser@example.com",
            "username": "newuser",
            "password": "NewPassword123!",
            "full_name": "New User",
            "role": UserRole.EMPLOYEE
        }
        
        result = await AuthController.register_user(
            email=user_data["email"],
            username=user_data["username"],
            password=user_data["password"],
            full_name=user_data["full_name"],
            role=user_data["role"]
        )
        
        assert result.email == user_data["email"]
        assert result.username == user_data["username"]
        assert result.full_name == user_data["full_name"]
        assert result.role == user_data["role"]
    
    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, db_client, test_user):
        """Test registration with duplicate email"""
        with pytest.raises(BadRequestException):
            await AuthController.register_user(
                email=test_user.email,
                username="different",
                password="Password123!",
                full_name="Different User",
                role=UserRole.EMPLOYEE
            )
    
    @pytest.mark.asyncio
    async def test_register_duplicate_username(self, db_client, test_user):
        """Test registration with duplicate username"""
        with pytest.raises(BadRequestException):
            await AuthController.register_user(
                email="different@example.com",
                username=test_user.username,
                password="Password123!",
                full_name="Different User",
                role=UserRole.EMPLOYEE
            )
    
    @pytest.mark.asyncio
    async def test_authenticate_success(self, db_client, test_user):
        """Test successful authentication"""
        result = await AuthController.authenticate_user(
            username=test_user.username,
            password="TestPassword123!"
        )
        
        assert result.access_token is not None
        assert result.token_type == "bearer"
        assert result.user.email == test_user.email
    
    @pytest.mark.asyncio
    async def test_authenticate_wrong_password(self, db_client, test_user):
        """Test authentication with wrong password"""
        with pytest.raises(UnauthorizedException):
            await AuthController.authenticate_user(
                username=test_user.username,
                password="WrongPassword123!"
            )
    
    @pytest.mark.asyncio
    async def test_authenticate_nonexistent_user(self, db_client):
        """Test authentication with nonexistent user"""
        with pytest.raises(UnauthorizedException):
            await AuthController.authenticate_user(
                username="nonexistent",
                password="Password123!"
            )
    
    @pytest.mark.asyncio
    async def test_authenticate_inactive_user(self, db_client, test_user):
        """Test authentication with inactive user"""
        # Deactivate user
        test_user.is_active = False
        await test_user.save()
        
        with pytest.raises(UnauthorizedException):
            await AuthController.authenticate_user(
                username=test_user.username,
                password="TestPassword123!"
            )
    
    @pytest.mark.asyncio
    async def test_get_current_user(self, db_client, test_user):
        """Test getting current user by ID"""
        result = await AuthController.get_current_user_by_id(str(test_user.id))
        
        assert result.id == test_user.id
        assert result.email == test_user.email
        assert result.username == test_user.username
    
    @pytest.mark.asyncio
    async def test_update_profile(self, db_client, test_user):
        """Test updating user profile"""
        new_name = "Updated Name"
        new_phone = "+9876543210"
        
        result = await AuthController.update_user_profile(
            user_id=str(test_user.id),
            full_name=new_name,
            phone=new_phone
        )
        
        assert result.full_name == new_name
        assert result.phone == new_phone
    
    @pytest.mark.asyncio
    async def test_change_password_success(self, db_client, test_user):
        """Test successful password change"""
        old_password = "TestPassword123!"
        new_password = "NewPassword123!"
        
        await AuthController.change_password(
            user_id=str(test_user.id),
            old_password=old_password,
            new_password=new_password
        )
        
        # Verify new password works
        result = await AuthController.authenticate_user(
            username=test_user.username,
            password=new_password
        )
        assert result.access_token is not None
    
    @pytest.mark.asyncio
    async def test_change_password_wrong_old_password(self, db_client, test_user):
        """Test password change with wrong old password"""
        with pytest.raises(UnauthorizedException):
            await AuthController.change_password(
                user_id=str(test_user.id),
                old_password="WrongPassword!",
                new_password="NewPassword123!"
            )
