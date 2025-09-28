"""
User model definitions including Pydantic schemas and MongoDB document structure.
"""
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator
from bson import ObjectId
import re

class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(cls, _source_type, _handler):
        from pydantic_core import core_schema
        return core_schema.json_or_python_schema(
            json_schema=core_schema.str_schema(),
            python_schema=core_schema.union_schema([
                core_schema.is_instance_schema(ObjectId),
                core_schema.chain_schema([
                    core_schema.str_schema(),
                    core_schema.no_info_plain_validator_function(cls.validate),
                ])
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda x: str(x)
            ),
        )

    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return v
        if isinstance(v, str) and ObjectId.is_valid(v):
            return ObjectId(v)
        raise ValueError("Invalid ObjectId")

class UserRegistrationRequest(BaseModel):
    """Request model for user registration"""
    client_id: str = Field(..., description="Unique client identifier")
    name: str = Field(..., description="User's full name")
    email: EmailStr = Field(..., description="User's email address")
    phone: str = Field(..., description="User's phone number")
    password: str = Field(..., description="User's password")
    initial_amount: float = Field(..., ge=0, description="Initial portfolio amount")

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        if not v.replace(' ', '').isalpha():
            raise ValueError('Name must contain only letters and spaces')
        return v

    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        if not re.match(r'^\d{10}$', v):
            raise ValueError('Phone must be exactly 10 digits')
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Password cannot be empty')
        return v

class UserInDB(BaseModel):
    """User document model for MongoDB"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    client_id: str
    name: str
    email: str
    phone: str
    password_hash: str
    role: str = "user"

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }

class UserResponse(BaseModel):
    """Response model for user data"""
    id: str
    client_id: str
    name: str
    email: str
    phone: str
    role: str

class UserLoginRequest(BaseModel):
    """Request model for user login"""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Password cannot be empty')
        return v

class UserLoginResponse(BaseModel):
    """Response model for user login"""
    message: str
    user: UserResponse
    token: str
