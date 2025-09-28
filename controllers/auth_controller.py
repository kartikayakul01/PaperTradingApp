"""
Authentication controller with FastAPI routers for user registration and authentication.
"""
from fastapi import APIRouter, HTTPException, status, Response
from pydantic import ValidationError

from models.user import UserRegistrationRequest, UserLoginRequest, UserLoginResponse
from services.auth_service import AuthService

auth_router = APIRouter()
auth_service = AuthService()

@auth_router.post("/register", status_code=status.HTTP_200_OK)
async def register_user(registration_data: UserRegistrationRequest):
    """
    Register a new user.
    
    Args:
        registration_data: User registration request containing client_id, name, email, phone, password, initial_amount
        
    Returns:
        JSON response with success message or error details
        
    Raises:
        HTTPException: If validation fails or registration encounters an error
    """
    try:
        # Call the auth service to handle registration
        result = await auth_service.register_user(registration_data)
        
        if result["success"]:
            return {"message": result["message"]}
        else:
            raise HTTPException(
                status_code=result["status_code"],
                detail=result["message"]
            )
            
    except ValidationError as e:
        # Handle Pydantic validation errors
        error_details = []
        for error in e.errors():
            field = error["loc"][-1] if error["loc"] else "unknown"
            message = error["msg"]
            error_details.append(f"{field}: {message}")
        
        error_msg = f"Registration failed for client_id={getattr(registration_data, 'client_id', 'unknown')}: Validation errors - {', '.join(error_details)}"
        print(error_msg)
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Validation failed",
                "errors": error_details
            }
        )
    
    except Exception as e:
        # Handle unexpected errors
        error_msg = f"Registration failed: Unexpected error - {str(e)}"
        print(error_msg)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@auth_router.post("/login", status_code=status.HTTP_200_OK, response_model=UserLoginResponse)
async def login_user(login_data: UserLoginRequest, response: Response):
    """
    Authenticate user and return JWT token.
    
    Args:
        login_data: User login request containing email and password
        response: FastAPI Response object to set headers
        
    Returns:
        JSON response with user data and JWT token
        
    Raises:
        HTTPException: If validation fails or authentication encounters an error
    """
    try:
        # Call the auth service to handle login
        result = await auth_service.login_user(login_data)
        
        if result["success"]:
            # Set JWT token in response header
            response.headers["Authorization"] = f"Bearer {result['token']}"
            
            return UserLoginResponse(
                message=result["message"],
                user=result["user"],
                token=result["token"]
            )
        else:
            raise HTTPException(
                status_code=result["status_code"],
                detail=result["message"]
            )
            
    except ValidationError as e:
        # Handle Pydantic validation errors
        error_details = []
        for error in e.errors():
            field = error["loc"][-1] if error["loc"] else "unknown"
            message = error["msg"]
            error_details.append(f"{field}: {message}")
        
        error_msg = f"Login failed for email={getattr(login_data, 'email', 'unknown')}: Validation errors - {', '.join(error_details)}"
        print(error_msg)
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Validation failed",
                "errors": error_details
            }
        )
    
    except Exception as e:
        # Handle unexpected errors
        error_msg = f"Login failed: Unexpected error - {str(e)}"
        print(error_msg)
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
