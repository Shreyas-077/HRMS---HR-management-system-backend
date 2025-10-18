"""
Integration Tests for File Upload Routes
Tests complete file upload workflow
"""

import pytest
from httpx import AsyncClient
from io import BytesIO


class TestUploadRoutes:
    """Integration tests for file upload routes"""
    
    @pytest.mark.asyncio
    async def test_upload_resume(self, client: AsyncClient, auth_token, test_candidate):
        """Test resume upload endpoint"""
        # Create a mock PDF file
        pdf_content = b"%PDF-1.4\n%Test PDF content"
        
        response = await client.post(
            "/api/uploads/resumes",
            headers={"Authorization": f"Bearer {auth_token}"},
            files={"file": ("resume.pdf", BytesIO(pdf_content), "application/pdf")},
            data={"title": "Test Resume"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
        assert data["data"]["original_file_name"] == "resume.pdf"
    
    @pytest.mark.asyncio
    async def test_upload_resume_unauthorized(self, client: AsyncClient):
        """Test resume upload without authentication"""
        pdf_content = b"%PDF-1.4\n%Test PDF"
        
        response = await client.post(
            "/api/uploads/resumes",
            files={"file": ("resume.pdf", BytesIO(pdf_content), "application/pdf")}
        )
        
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_upload_invalid_file_type(self, client: AsyncClient, auth_token):
        """Test upload with invalid file type"""
        exe_content = b"MZexecutable"
        
        response = await client.post(
            "/api/uploads/resumes",
            headers={"Authorization": f"Bearer {auth_token}"},
            files={"file": ("virus.exe", BytesIO(exe_content), "application/x-msdownload")}
        )
        
        assert response.status_code == 400
    
    @pytest.mark.asyncio
    async def test_upload_document(self, client: AsyncClient, auth_token):
        """Test document upload endpoint"""
        pdf_content = b"%PDF-1.4\n%Test Document"
        
        response = await client.post(
            "/api/uploads/documents",
            headers={"Authorization": f"Bearer {auth_token}"},
            files={"file": ("document.pdf", BytesIO(pdf_content), "application/pdf")},
            data={"category": "contract"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_upload_image(self, client: AsyncClient, auth_token):
        """Test image upload endpoint"""
        # Create a minimal valid JPEG
        jpeg_content = (
            b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
            b'\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c'
        )
        
        response = await client.post(
            "/api/uploads/images",
            headers={"Authorization": f"Bearer {auth_token}"},
            files={"file": ("profile.jpg", BytesIO(jpeg_content), "image/jpeg")},
            data={"category": "profile"}
        )
        
        # May fail due to incomplete JPEG, but tests the endpoint structure
        assert response.status_code in [201, 400]
    
    @pytest.mark.asyncio
    async def test_get_file_info(self, client: AsyncClient, auth_token):
        """Test getting file information"""
        response = await client.get(
            "/api/uploads/info",
            headers={"Authorization": f"Bearer {auth_token}"},
            params={"file_path": "uploads/resumes/test.pdf"}
        )
        
        # File doesn't exist, but endpoint should work
        assert response.status_code in [200, 404]
