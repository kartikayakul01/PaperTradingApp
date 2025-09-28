"""
User repository for database operations.
"""
from typing import Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from core.database import get_database
from models.user import UserInDB

class UserRepository:
    def __init__(self):
        self.database: AsyncIOMotorDatabase = None
        self.collection = None
    
    def _get_collection(self):
        if self.collection is None:
            self.database = get_database()
            self.collection = self.database.users
        return self.collection

    async def create_user(self, user_data: dict) -> ObjectId:
        """
        Create a new user in the database.
        
        Args:
            user_data: Dictionary containing user data
            
        Returns:
            ObjectId of the created user
        """
        collection = self._get_collection()
        result = await collection.insert_one(user_data)
        return result.inserted_id

    async def get_user_by_client_id(self, client_id: str) -> Optional[UserInDB]:
        """
        Get user by client_id.
        
        Args:
            client_id: Unique client identifier
            
        Returns:
            UserInDB object if found, None otherwise
        """
        collection = self._get_collection()
        user_doc = await collection.find_one({"client_id": client_id})
        if user_doc:
            return UserInDB(**user_doc)
        return None

    async def get_user_by_email(self, email: str) -> Optional[UserInDB]:
        """
        Get user by email.
        
        Args:
            email: User's email address
            
        Returns:
            UserInDB object if found, None otherwise
        """
        collection = self._get_collection()
        user_doc = await collection.find_one({"email": email})
        if user_doc:
            return UserInDB(**user_doc)
        return None

    async def get_user_by_id(self, user_id: ObjectId) -> Optional[UserInDB]:
        """
        Get user by ObjectId.
        
        Args:
            user_id: User's ObjectId
            
        Returns:
            UserInDB object if found, None otherwise
        """
        collection = self._get_collection()
        user_doc = await collection.find_one({"_id": user_id})
        if user_doc:
            return UserInDB(**user_doc)
        return None

    async def client_id_exists(self, client_id: str) -> bool:
        """
        Check if client_id already exists.
        
        Args:
            client_id: Client ID to check
            
        Returns:
            True if exists, False otherwise
        """
        collection = self._get_collection()
        count = await collection.count_documents({"client_id": client_id})
        return count > 0
