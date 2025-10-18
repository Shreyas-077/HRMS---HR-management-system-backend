"""
Authentication middleware for JWT token verification and user extraction
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from beanie import PydanticObjectId

from app.models.user import User, UserRole
from app.utils.jwt import verify_token
from app.utils.exceptions import UnauthorizedException, ForbiddenException

# HTTPBearer scheme for extracting Bearer token from Authorization header
security = HTTPBearer()


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """
    Extract and verify JWT token from Authorization header.
    Returns authenticated User object.
    
    Args:
        credentials: HTTP Bearer credentials from Authorization header
        
    Returns:
        User: Authenticated user object from database
        
    Raises:
        UnauthorizedException: If token is invalid or user not found
    """
    # Extract token from credentials
    token = credentials.credentials
    
    # Verify token and extract payload
    payload = verify_token(token)
    
    if not payload:
        raise UnauthorizedException(detail="Invalid or expired token")
    
    # Extract user_id from payload
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedException(detail="Invalid token payload")
    
    # Query user from database
    try:
        user = await User.get(PydanticObjectId(user_id))
    except Exception:
        raise UnauthorizedException(detail="User not found")
    
    if not user:
        raise UnauthorizedException(detail="User not found")
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Verify that the current user is active.
    
    Args:
        current_user: User object from get_current_user
        
    Returns:
        User: Active user object
        
    Raises:
        ForbiddenException: If user account is deactivated
    """
    if not current_user.is_active:
        raise ForbiddenException(detail="User account is deactivated")
    
    return current_user


# Role-based access control dependencies

async def require_admin(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Require user to have admin role.
    
    Args:
        current_user: Active user object
        
    Returns:
        User: Admin user object
        
    Raises:
        ForbiddenException: If user is not an admin
    """
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenException(detail="Admin access required")
    
    return current_user


async def require_hr(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Require user to have HR or admin role.
    
    Args:
        current_user: Active user object
        
    Returns:
        User: HR or admin user object
        
    Raises:
        ForbiddenException: If user is not HR or admin
    """
    if current_user.role not in [UserRole.HR, UserRole.ADMIN]:
        raise ForbiddenException(detail="HR access required")
    
    return current_user


async def require_hr_or_admin(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Require user to have HR or admin role (alias for require_hr for clarity).
    
    Args:
        current_user: Active user object
        
    Returns:
        User: HR or admin user object
        
    Raises:
        ForbiddenException: If user is not HR or admin
    """
    if current_user.role not in [UserRole.HR, UserRole.ADMIN]:
        raise ForbiddenException(detail="HR or Admin access required")
    
    return current_user


async def require_manager(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Require user to have manager, HR, or admin role.
    
    Args:
        current_user: Active user object
        
    Returns:
        User: Manager, HR, or admin user object
        
    Raises:
        ForbiddenException: If user is not a manager, HR, or admin
    """
    if current_user.role not in [UserRole.MANAGER, UserRole.HR, UserRole.ADMIN]:
        raise ForbiddenException(detail="Manager access required")
    
    return current_user


async def require_employee(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Require user to have employee role (any internal role).
    
    Args:
        current_user: Active user object
        
    Returns:
        User: Employee, manager, HR, or admin user object
        
    Raises:
        ForbiddenException: If user is not an internal employee
    """
    if current_user.role == UserRole.CANDIDATE:
        raise ForbiddenException(detail="Employee access required")
    
    return current_user


async def require_candidate(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    Require user to have candidate role.
    
    Args:
        current_user: Active user object
        
    Returns:
        User: Candidate user object
        
    Raises:
        ForbiddenException: If user is not a candidate
    """
    if current_user.role != UserRole.CANDIDATE:
        raise ForbiddenException(detail="Candidate access required")
    
    return current_user


# Make HTTPBearer optional for endpoints that allow anonymous access
optional_security = HTTPBearer(auto_error=False)


async def optional_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(optional_security)) -> Optional[User]:
    """
    Extract user from token if provided, otherwise return None.
    Useful for endpoints that work for both authenticated and anonymous users.
    
    Args:
        credentials: Optional HTTP Bearer credentials from Authorization header
        
    Returns:
        Optional[User]: User object if authenticated, None otherwise
    """
    if not credentials:
        return None
    
    try:
        # Create a mock credentials object to pass to get_current_user
        from fastapi.security import HTTPAuthorizationCredentials
        mock_credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials=credentials.credentials
        )
        return await get_current_user(mock_credentials)
    except (UnauthorizedException, HTTPException):
        return None


def check_resource_ownership(
    user: User,
    resource_user_id: str,
    allow_roles: Optional[list[UserRole]] = None
) -> bool:
    """
    Check if user owns a resource or has privileged role.
    
    Args:
        user: Current authenticated user
        resource_user_id: User ID of resource owner
        allow_roles: Roles that can access any resource (default: [ADMIN, HR])
        
    Returns:
        bool: True if user can access resource
        
    Raises:
        ForbiddenException: If user cannot access resource
    """
    if allow_roles is None:
        allow_roles = [UserRole.ADMIN, UserRole.HR]
    
    # Check if user has privileged role
    if user.role in allow_roles:
        return True
    
    # Check if user owns the resource
    if str(user.id) == str(resource_user_id):
        return True
    
    raise ForbiddenException(detail="You do not have permission to access this resource")


def check_manager_access(
    user: User,
    employee_manager_id: Optional[str]
) -> bool:
    """
    Check if user is the manager of an employee.
    
    Args:
        user: Current authenticated user
        employee_manager_id: Manager ID of the employee
        
    Returns:
        bool: True if user is the manager
        
    Raises:
        ForbiddenException: If user is not the manager
    """
    # Admins and HR can access all
    if user.role in [UserRole.ADMIN, UserRole.HR]:
        return True
    
    # Check if user is a manager
    if user.role != UserRole.MANAGER:
        raise ForbiddenException(detail="Manager access required")
    
    # Check if user is the assigned manager
    if user.employee_id and str(user.employee_id) == str(employee_manager_id):
        return True
    
    raise ForbiddenException(detail="You are not the manager of this employee")
