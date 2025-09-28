"""
Portfolio repository for database operations.
"""
from typing import Optional
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from core.database import get_database
from models.portfolio import PortfolioInDB

class PortfolioRepository:
    def __init__(self):
        self.database: AsyncIOMotorDatabase = None
        self.collection = None
    
    def _get_collection(self):
        if self.collection is None:
            self.database = get_database()
            self.collection = self.database.portfolios
        return self.collection

    async def create_portfolio(self, portfolio_data: dict) -> ObjectId:
        """
        Create a new portfolio in the database.
        
        Args:
            portfolio_data: Dictionary containing portfolio data
            
        Returns:
            ObjectId of the created portfolio
        """
        collection = self._get_collection()
        result = await collection.insert_one(portfolio_data)
        return result.inserted_id

    async def get_portfolio_by_user_id(self, user_id: ObjectId) -> Optional[PortfolioInDB]:
        """
        Get portfolio by user_id.
        
        Args:
            user_id: User's ObjectId
            
        Returns:
            PortfolioInDB object if found, None otherwise
        """
        collection = self._get_collection()
        portfolio_doc = await collection.find_one({"user_id": user_id})
        if portfolio_doc:
            return PortfolioInDB(**portfolio_doc)
        return None

    async def update_portfolio(self, user_id: ObjectId, update_data: dict) -> bool:
        """
        Update portfolio data.
        
        Args:
            user_id: User's ObjectId
            update_data: Dictionary containing fields to update
            
        Returns:
            True if update successful, False otherwise
        """
        collection = self._get_collection()
        result = await collection.update_one(
            {"user_id": user_id},
            {"$set": update_data}
        )
        return result.modified_count > 0
