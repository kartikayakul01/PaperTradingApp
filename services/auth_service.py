"""
Authentication service containing business logic for user registration and authentication.
"""
from typing import Dict, Any
from bson import ObjectId

from models.user import UserRegistrationRequest, UserInDB, UserLoginRequest, UserResponse
from models.portfolio import PortfolioInDB
from repositories.user_repository import UserRepository
from repositories.portfolio_repository import PortfolioRepository
from utils.security import hash_password, verify_password, create_jwt_token

class AuthService:
    def __init__(self):
        self.user_repo = UserRepository()
        self.portfolio_repo = PortfolioRepository()

    async def register_user(self, registration_data: UserRegistrationRequest) -> Dict[str, Any]:
        """
        Register a new user with validation and portfolio creation.
        
        Args:
            registration_data: User registration request data
            
        Returns:
            Dictionary with success status and message or error details
        """
        try:
            # Check if client_id already exists
            if await self.user_repo.client_id_exists(registration_data.client_id):
                error_msg = f"Registration failed for client_id={registration_data.client_id}: Client ID already exists"
                print(error_msg)
                return {
                    "success": False,
                    "message": "Client ID already exists",
                    "status_code": 400
                }

            # Check if email already exists
            existing_user = await self.user_repo.get_user_by_email(registration_data.email)
            if existing_user:
                error_msg = f"Registration failed for client_id={registration_data.client_id}: Email already registered"
                print(error_msg)
                return {
                    "success": False,
                    "message": "Email already registered",
                    "status_code": 400
                }

            # Hash the password
            password_hash = hash_password(registration_data.password)

            # Create user document
            user_data = {
                "client_id": registration_data.client_id,
                "name": registration_data.name,
                "email": registration_data.email,
                "phone": registration_data.phone,
                "password_hash": password_hash,
                "role": "user"
            }

            # Insert user into database
            user_id = await self.user_repo.create_user(user_data)

            # Create portfolio document
            portfolio_data = {
                "user_id": user_id,
                "available_margin": registration_data.initial_amount,
                "utilized_margin": 0,
                "total_pnl": 0
            }

            # Insert portfolio into database
            await self.portfolio_repo.create_portfolio(portfolio_data)

            print(f"User registered successfully: client_id={registration_data.client_id}")
            return {
                "success": True,
                "message": "User created successfully",
                "status_code": 200
            }

        except Exception as e:
            error_msg = f"Registration failed for client_id={registration_data.client_id}: {str(e)}"
            print(error_msg)
            return {
                "success": False,
                "message": "Internal server error during registration",
                "status_code": 500
            }

    async def login_user(self, login_data: UserLoginRequest) -> Dict[str, Any]:
        """
        Authenticate user and return JWT token.
        
        Args:
            login_data: User login request data
            
        Returns:
            Dictionary with success status, user data, token, and message or error details
        """
        
        try:
            # Get user by email
            user_doc = await self.user_repo.get_user_by_email(login_data.email)
            
            if not user_doc:
                error_msg = f"Login failed for email={login_data.email}: User not found"
                print(error_msg)
                return {
                    "success": False,
                    "message": "Invalid email or password",
                    "status_code": 401
                }

            # Verify password
            if not verify_password(login_data.password, user_doc["password_hash"]):
                error_msg = f"Login failed for email={login_data.email}: Invalid password"
                print(error_msg)
                return {
                    "success": False,
                    "message": "Invalid email or password",
                    "status_code": 401
                }

            # Create user response object
            user_response = UserResponse(
                id=str(user_doc["_id"]),
                client_id=user_doc["client_id"],
                name=user_doc["name"],
                email=user_doc["email"],
                phone=user_doc["phone"],
                role=user_doc["role"]
            )

            # Create JWT token
            token_data = {
                "client_id": user_doc["client_id"],
                "email": user_doc["email"],
                "role": user_doc["role"]
            }
            token = create_jwt_token(token_data)

            print(f"User logged in successfully: email={login_data.email}")
            return {
                "success": True,
                "message": "Login successful",
                "user": user_response,
                "token": token,
                "status_code": 200
            }

        except Exception as e:
            error_msg = f"Login failed for email={login_data.email}: {str(e)}"
            print(f"DEBUG: Exception details: {type(e).__name__}: {str(e)}")
            import traceback
            print(f"DEBUG: Traceback: {traceback.format_exc()}")
            print(error_msg)
            return {
                "success": False,
                "message": "Internal server error during login",
                "status_code": 500
            }
