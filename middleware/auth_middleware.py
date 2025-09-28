"""
Authentication middleware and dependencies for FastAPI.
"""
import logging
from typing import Optional, Dict, Any
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from utils.security import verify_jwt_token

# Configure logging
logger = logging.getLogger(__name__)

# HTTP Bearer token scheme (do not auto-raise 403 on missing header)
security = HTTPBearer(auto_error=False)

class AuthenticationError(Exception):
    """Custom exception for authentication errors."""
    pass

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """
    Dependency to get current authenticated user from JWT token.
    
    Args:
        credentials: HTTP Bearer credentials from request header
        
    Returns:
        User data from JWT token payload
        
    Raises:
        HTTPException: If token is invalid or missing
    """
    try:
        # If no Authorization header, return 401
        if credentials is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Extract token from credentials
        token = credentials.credentials
        
        # Verify JWT token
        payload = verify_jwt_token(token)
        
        if not payload:
            logger.warning("Invalid or expired JWT token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Extract user information from payload
        user_data = {
            "client_id": payload.get("client_id"),
            "email": payload.get("email"),
            "role": payload.get("role", "user")
        }
        
        # Validate required fields
        if not user_data["client_id"] or not user_data["email"]:
            logger.error("JWT token missing required user data")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        logger.info(f"Authenticated user: {user_data['email']} (ID: {user_data['client_id']})")
        return user_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def get_optional_user(request: Request) -> Optional[Dict[str, Any]]:
    """
    Optional dependency to get current user if token is provided.
    
    Args:
        request: FastAPI request object
        
    Returns:
        User data if valid token provided, None otherwise
    """
    try:
        # Check for Authorization header
        authorization = request.headers.get("Authorization")
        
        if not authorization or not authorization.startswith("Bearer "):
            return None
        
        # Extract token
        token = authorization.split(" ")[1]
        
        # Verify JWT token
        payload = verify_jwt_token(token)
        
        if not payload:
            return None
        
        # Extract user information from payload
        user_data = {
            "client_id": payload.get("client_id"),
            "email": payload.get("email"),
            "role": payload.get("role", "user")
        }
        
        # Validate required fields
        if not user_data["client_id"] or not user_data["email"]:
            return None
        
        return user_data
        
    except Exception as e:
        logger.debug(f"Optional authentication failed: {e}")
        return None

def require_role(required_role: str):
    """
    Dependency factory to require specific user role.
    
    Args:
        required_role: Required user role (e.g., "admin", "user")
        
    Returns:
        Dependency function that checks user role
    """
    async def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = current_user.get("role", "user")
        
        if user_role != required_role and user_role != "admin":  # Admin can access everything
            logger.warning(f"User {current_user['email']} attempted to access {required_role} endpoint with role {user_role}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {required_role}"
            )
        
        return current_user
    
    return role_checker

# Common dependencies
CurrentUser = Depends(get_current_user)
OptionalUser = Depends(get_optional_user)
AdminUser = require_role("admin")
