"""
File Upload Service
Handles file uploads, validation, storage (local and S3), and management
"""

import os
import uuid
import hashlib
from datetime import datetime
from typing import Optional, List, Tuple
from pathlib import Path

from fastapi import UploadFile, HTTPException, status
from loguru import logger
import aiofiles

from ..config.settings import settings
from ..utils.exceptions import BadRequestException


class FileService:
    """Service for handling file uploads and management"""
    
    # Allowed file types for different categories
    ALLOWED_RESUME_TYPES = {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # .docx
    }
    
    ALLOWED_IMAGE_TYPES = {
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/gif",
        "image/webp",
    }
    
    ALLOWED_DOCUMENT_TYPES = {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",  # .docx
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
        "text/plain",
        "text/csv",
    }
    
    # File size limits (in bytes)
    MAX_RESUME_SIZE = 5 * 1024 * 1024  # 5 MB
    MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB
    MAX_DOCUMENT_SIZE = 10 * 1024 * 1024  # 10 MB
    
    # File extensions mapping
    EXTENSION_MAP = {
        "application/pdf": ".pdf",
        "application/msword": ".doc",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
        "application/vnd.ms-excel": ".xls",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
        "text/plain": ".txt",
        "text/csv": ".csv",
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/gif": ".gif",
        "image/webp": ".webp",
    }
    
    def __init__(self):
        """Initialize file service with upload directories"""
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.resume_dir = self.upload_dir / "resumes"
        self.document_dir = self.upload_dir / "documents"
        self.image_dir = self.upload_dir / "images"
        self.temp_dir = self.upload_dir / "temp"
        
        # Create directories if they don't exist
        for directory in [self.resume_dir, self.document_dir, self.image_dir, self.temp_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"File service initialized. Upload directory: {self.upload_dir}")
    
    @staticmethod
    def generate_unique_filename(original_filename: str, content_type: str) -> str:
        """
        Generate a unique filename using UUID and timestamp
        
        Args:
            original_filename: Original file name
            content_type: MIME type of the file
            
        Returns:
            Unique filename with appropriate extension
        """
        # Get file extension from content type or original filename
        extension = FileService.EXTENSION_MAP.get(content_type)
        
        if not extension:
            # Fallback to original extension if content type not mapped
            _, ext = os.path.splitext(original_filename)
            extension = ext if ext else ".bin"
        
        # Generate unique name: timestamp_uuid_extension
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        
        return f"{timestamp}_{unique_id}{extension}"
    
    @staticmethod
    def calculate_file_hash(file_path: Path) -> str:
        """
        Calculate SHA-256 hash of a file
        
        Args:
            file_path: Path to the file
            
        Returns:
            SHA-256 hash as hex string
        """
        sha256_hash = hashlib.sha256()
        
        with open(file_path, "rb") as f:
            # Read file in chunks to handle large files
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        
        return sha256_hash.hexdigest()
    
    @staticmethod
    def validate_file_type(content_type: str, allowed_types: set) -> bool:
        """
        Validate if file type is allowed
        
        Args:
            content_type: MIME type of the file
            allowed_types: Set of allowed MIME types
            
        Returns:
            True if valid, False otherwise
        """
        return content_type in allowed_types
    
    @staticmethod
    def validate_file_size(file_size: int, max_size: int) -> bool:
        """
        Validate if file size is within limit
        
        Args:
            file_size: Size of the file in bytes
            max_size: Maximum allowed size in bytes
            
        Returns:
            True if valid, False otherwise
        """
        return file_size <= max_size
    
    async def save_file(self, file: UploadFile, directory: Path) -> Tuple[str, str, int]:
        """
        Save uploaded file to specified directory
        
        Args:
            file: Uploaded file object
            directory: Directory to save the file
            
        Returns:
            Tuple of (filename, file_path, file_size)
        """
        # Generate unique filename
        filename = self.generate_unique_filename(file.filename, file.content_type)
        file_path = directory / filename
        
        # Save file
        file_size = 0
        async with aiofiles.open(file_path, 'wb') as f:
            while chunk := await file.read(1024 * 1024):  # Read 1MB at a time
                file_size += len(chunk)
                await f.write(chunk)
        
        logger.info(f"File saved: {filename} ({file_size} bytes)")
        
        return filename, str(file_path), file_size
    
    async def upload_resume(
        self,
        file: UploadFile,
        candidate_id: str,
        validate_content: bool = True
    ) -> dict:
        """
        Upload and validate resume file
        
        Args:
            file: Uploaded resume file
            candidate_id: ID of the candidate
            validate_content: Whether to validate file content (virus scan, etc.)
            
        Returns:
            Dictionary with file information
            
        Raises:
            BadRequestException: If validation fails
        """
        try:
            # Validate file type
            if not self.validate_file_type(file.content_type, self.ALLOWED_RESUME_TYPES):
                raise BadRequestException(
                    f"Invalid file type. Allowed types: PDF, DOC, DOCX. Got: {file.content_type}"
                )
            
            # Read file to get size
            content = await file.read()
            file_size = len(content)
            
            # Reset file pointer
            await file.seek(0)
            
            # Validate file size
            if not self.validate_file_size(file_size, self.MAX_RESUME_SIZE):
                raise BadRequestException(
                    f"File size exceeds maximum limit of {self.MAX_RESUME_SIZE / (1024*1024):.1f}MB"
                )
            
            # Create candidate-specific directory
            candidate_dir = self.resume_dir / candidate_id
            candidate_dir.mkdir(exist_ok=True)
            
            # Save file
            filename, file_path, saved_size = await self.save_file(file, candidate_dir)
            
            # Calculate file hash
            file_hash = self.calculate_file_hash(Path(file_path))
            
            # Optional: Virus scanning (placeholder for integration)
            if validate_content and settings.ENABLE_VIRUS_SCAN:
                logger.info(f"Virus scanning enabled for file: {filename}")
                # TODO: Integrate with virus scanning service (ClamAV, VirusTotal, etc.)
                # scan_result = await self.scan_file(file_path)
                # if not scan_result.is_safe:
                #     os.remove(file_path)
                #     raise BadRequestException("File contains malicious content")
            
            logger.info(f"Resume uploaded successfully for candidate {candidate_id}: {filename}")
            
            return {
                "filename": filename,
                "original_filename": file.filename,
                "file_path": file_path,
                "relative_path": f"resumes/{candidate_id}/{filename}",
                "file_size": saved_size,
                "content_type": file.content_type,
                "file_hash": file_hash,
                "uploaded_at": datetime.utcnow(),
            }
            
        except BadRequestException:
            raise
        except Exception as e:
            logger.error(f"Error uploading resume: {str(e)}")
            raise BadRequestException(f"Failed to upload resume: {str(e)}")
    
    async def upload_document(
        self,
        file: UploadFile,
        category: str = "general",
        validate_content: bool = True
    ) -> dict:
        """
        Upload general document
        
        Args:
            file: Uploaded document file
            category: Document category (general, contract, report, etc.)
            validate_content: Whether to validate file content
            
        Returns:
            Dictionary with file information
            
        Raises:
            BadRequestException: If validation fails
        """
        try:
            # Validate file type
            if not self.validate_file_type(file.content_type, self.ALLOWED_DOCUMENT_TYPES):
                raise BadRequestException(
                    f"Invalid file type. Allowed types: PDF, DOC, DOCX, XLS, XLSX, TXT, CSV. Got: {file.content_type}"
                )
            
            # Read file to get size
            content = await file.read()
            file_size = len(content)
            
            # Reset file pointer
            await file.seek(0)
            
            # Validate file size
            if not self.validate_file_size(file_size, self.MAX_DOCUMENT_SIZE):
                raise BadRequestException(
                    f"File size exceeds maximum limit of {self.MAX_DOCUMENT_SIZE / (1024*1024):.1f}MB"
                )
            
            # Create category-specific directory
            category_dir = self.document_dir / category
            category_dir.mkdir(exist_ok=True)
            
            # Save file
            filename, file_path, saved_size = await self.save_file(file, category_dir)
            
            # Calculate file hash
            file_hash = self.calculate_file_hash(Path(file_path))
            
            logger.info(f"Document uploaded successfully: {filename} (category: {category})")
            
            return {
                "filename": filename,
                "original_filename": file.filename,
                "file_path": file_path,
                "relative_path": f"documents/{category}/{filename}",
                "file_size": saved_size,
                "content_type": file.content_type,
                "file_hash": file_hash,
                "category": category,
                "uploaded_at": datetime.utcnow(),
            }
            
        except BadRequestException:
            raise
        except Exception as e:
            logger.error(f"Error uploading document: {str(e)}")
            raise BadRequestException(f"Failed to upload document: {str(e)}")
    
    async def upload_image(
        self,
        file: UploadFile,
        category: str = "profile",
    ) -> dict:
        """
        Upload image file
        
        Args:
            file: Uploaded image file
            category: Image category (profile, company, etc.)
            
        Returns:
            Dictionary with file information
            
        Raises:
            BadRequestException: If validation fails
        """
        try:
            # Validate file type
            if not self.validate_file_type(file.content_type, self.ALLOWED_IMAGE_TYPES):
                raise BadRequestException(
                    f"Invalid file type. Allowed types: JPEG, PNG, GIF, WEBP. Got: {file.content_type}"
                )
            
            # Read file to get size
            content = await file.read()
            file_size = len(content)
            
            # Reset file pointer
            await file.seek(0)
            
            # Validate file size
            if not self.validate_file_size(file_size, self.MAX_IMAGE_SIZE):
                raise BadRequestException(
                    f"File size exceeds maximum limit of {self.MAX_IMAGE_SIZE / (1024*1024):.1f}MB"
                )
            
            # Create category-specific directory
            category_dir = self.image_dir / category
            category_dir.mkdir(exist_ok=True)
            
            # Save file
            filename, file_path, saved_size = await self.save_file(file, category_dir)
            
            # Calculate file hash
            file_hash = self.calculate_file_hash(Path(file_path))
            
            logger.info(f"Image uploaded successfully: {filename} (category: {category})")
            
            return {
                "filename": filename,
                "original_filename": file.filename,
                "file_path": file_path,
                "relative_path": f"images/{category}/{filename}",
                "file_size": saved_size,
                "content_type": file.content_type,
                "file_hash": file_hash,
                "category": category,
                "uploaded_at": datetime.utcnow(),
            }
            
        except BadRequestException:
            raise
        except Exception as e:
            logger.error(f"Error uploading image: {str(e)}")
            raise BadRequestException(f"Failed to upload image: {str(e)}")
    
    async def delete_file(self, file_path: str) -> bool:
        """
        Delete a file from the file system
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            path = Path(file_path)
            
            if path.exists() and path.is_file():
                path.unlink()
                logger.info(f"File deleted: {file_path}")
                return True
            else:
                logger.warning(f"File not found: {file_path}")
                return False
                
        except Exception as e:
            logger.error(f"Error deleting file {file_path}: {str(e)}")
            return False
    
    def get_file_info(self, file_path: str) -> Optional[dict]:
        """
        Get information about a file
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary with file information or None if not found
        """
        try:
            path = Path(file_path)
            
            if not path.exists() or not path.is_file():
                return None
            
            stats = path.stat()
            
            return {
                "filename": path.name,
                "file_path": str(path),
                "file_size": stats.st_size,
                "created_at": datetime.fromtimestamp(stats.st_ctime),
                "modified_at": datetime.fromtimestamp(stats.st_mtime),
            }
            
        except Exception as e:
            logger.error(f"Error getting file info for {file_path}: {str(e)}")
            return None
    
    def list_files(self, directory: Path, pattern: str = "*") -> List[dict]:
        """
        List all files in a directory
        
        Args:
            directory: Directory to list files from
            pattern: Glob pattern for filtering files
            
        Returns:
            List of file information dictionaries
        """
        try:
            if not directory.exists():
                return []
            
            files = []
            for file_path in directory.glob(pattern):
                if file_path.is_file():
                    info = self.get_file_info(str(file_path))
                    if info:
                        files.append(info)
            
            return files
            
        except Exception as e:
            logger.error(f"Error listing files in {directory}: {str(e)}")
            return []
    
    async def cleanup_temp_files(self, older_than_hours: int = 24) -> int:
        """
        Clean up temporary files older than specified hours
        
        Args:
            older_than_hours: Delete files older than this many hours
            
        Returns:
            Number of files deleted
        """
        try:
            deleted_count = 0
            cutoff_time = datetime.utcnow().timestamp() - (older_than_hours * 3600)
            
            for file_path in self.temp_dir.glob("*"):
                if file_path.is_file():
                    stats = file_path.stat()
                    if stats.st_mtime < cutoff_time:
                        file_path.unlink()
                        deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} temporary files older than {older_than_hours} hours")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error cleaning up temporary files: {str(e)}")
            return 0


# Singleton instance
file_service = FileService()
