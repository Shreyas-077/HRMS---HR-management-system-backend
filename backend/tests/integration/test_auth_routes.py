"""
Integration Tests for Authentication Routes
Tests complete authentication workflow
"""

import pytest
from httpx import AsyncClient


class TestAuthRoutes:
    """Integration tests for authentication routes"""
    
    @pytest.mark.asyncio
    async def test_register_endpoint(self, client: AsyncClient, db_client):
        """Test user registration endpoint"""
        response = await client.post(
            "/api/auth/register",
            json={
                "email": "integration@example.com",
                "username": "integrationuser",
                "password": "Password123!",
                "full_name": "Integration User"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["email"] == "integration@example.com"
        assert data["data"]["username"] == "integrationuser"
    
    @pytest.mark.asyncio
    async def test_login_endpoint(self, client: AsyncClient, test_user):
        """Test user login endpoint"""
        response = await client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "TestPassword123!"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"
    
    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, client: AsyncClient, test_user):
        """Test login with invalid credentials"""
        response = await client.post(
            "/api/auth/login",
            json={
                "username": "testuser",
                "password": "WrongPassword!"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert data["success"] is False
    
    @pytest.mark.asyncio
    async def test_get_profile(self, client: AsyncClient, auth_token, test_user):
        """Test getting user profile"""
        response = await client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["email"] == test_user.email
    
    @pytest.mark.asyncio
    async def test_get_profile_unauthorized(self, client: AsyncClient):
        """Test getting profile without authentication"""
        response = await client.get("/api/auth/me")
        
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_update_profile(self, client: AsyncClient, auth_token):
        """Test updating user profile"""
        response = await client.put(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "full_name": "Updated Test User",
                "phone": "+1234567890"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["full_name"] == "Updated Test User"
    
    @pytest.mark.asyncio
    async def test_change_password(self, client: AsyncClient, auth_token, test_user):
        """Test password change"""
        response = await client.post(
            "/api/auth/change-password",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "old_password": "TestPassword123!",
                "new_password": "NewPassword123!"
            }
        )
        
        assert response.status_code == 200
        
        # Verify new password works
        login_response = await client.post(
            "/api/auth/login",
            json={
                "username": test_user.username,
                "password": "NewPassword123!"
            }
        )
        assert login_response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_logout(self, client: AsyncClient, auth_token):
        """Test user logout"""
        response = await client.post(
            "/api/auth/logout",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
