"""
Unit Tests for File Service
Tests file upload, validation, and management
"""

import pytest
from pathlib import Path
from fastapi import UploadFile
from io import BytesIO

from app.services.file_service import file_service
from app.utils.exceptions import BadRequestException


class TestFileService:
    """Test cases for FileService"""
    
    @pytest.mark.asyncio
    async def test_generate_unique_filename(self):
        """Test unique filename generation"""
        filename1 = file_service.generate_unique_filename("test.pdf")
        filename2 = file_service.generate_unique_filename("test.pdf")
        
        assert filename1 != filename2
        assert filename1.endswith(".pdf")
        assert filename2.endswith(".pdf")
    
    @pytest.mark.asyncio
    async def test_validate_file_type_valid(self):
        """Test file type validation with valid file"""
        # Create a mock PDF file
        content = b"%PDF-1.4\n%..."
        file = UploadFile(
            filename="test.pdf",
            file=BytesIO(content)
        )
        file.content_type = "application/pdf"
        
        allowed_types = {"application/pdf"}
        result = file_service.validate_file_type(file, allowed_types)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_file_type_invalid(self):
        """Test file type validation with invalid file"""
        file = UploadFile(
            filename="test.exe",
            file=BytesIO(b"MZ...")
        )
        file.content_type = "application/x-msdownload"
        
        allowed_types = {"application/pdf"}
        
        with pytest.raises(BadRequestException):
            file_service.validate_file_type(file, allowed_types)
    
    @pytest.mark.asyncio
    async def test_validate_file_size_valid(self):
        """Test file size validation with valid size"""
        content = b"x" * 1024  # 1KB
        file = UploadFile(
            filename="test.txt",
            file=BytesIO(content)
        )
        
        result = file_service.validate_file_size(file, max_size=2048)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_validate_file_size_invalid(self):
        """Test file size validation with oversized file"""
        content = b"x" * 2048  # 2KB
        file = UploadFile(
            filename="test.txt",
            file=BytesIO(content)
        )
        
        with pytest.raises(BadRequestException):
            file_service.validate_file_size(file, max_size=1024)
    
    @pytest.mark.asyncio
    async def test_calculate_file_hash(self):
        """Test SHA-256 hash calculation"""
        content = b"test content"
        hash1 = await file_service.calculate_file_hash(BytesIO(content))
        hash2 = await file_service.calculate_file_hash(BytesIO(content))
        
        assert hash1 == hash2
        assert hash1.startswith("sha256:")
    
    @pytest.mark.asyncio
    async def test_get_file_info_nonexistent(self):
        """Test getting info for nonexistent file"""
        info = file_service.get_file_info("/nonexistent/file.txt")
        assert info is None
    
    @pytest.mark.asyncio
    async def test_upload_resume_validation(self):
        """Test resume upload validation"""
        # Create invalid file (wrong type)
        file = UploadFile(
            filename="test.txt",
            file=BytesIO(b"test content")
        )
        file.content_type = "text/plain"
        
        with pytest.raises(BadRequestException):
            await file_service.upload_resume(
                file=file,
                candidate_id="test123",
                validate_content=True
            )
