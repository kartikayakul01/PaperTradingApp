"""
Portfolio repository for database operations.
"""
from typing import Optional, Dict, Any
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

    async def update_portfolio(self, user_id: ObjectId, update_data: dict = None, **kwargs) -> bool:
        """
        Update portfolio data.
        
        Args:
            user_id: User's ObjectId
            update_data: Dictionary containing fields to update (optional)
            kwargs: Alternative way to pass fields (backward-compat for tests)
            
        Returns:
            True if update successful, False otherwise
        """
        collection = self._get_collection()
        payload = update_data if update_data is not None else kwargs
        result = await collection.update_one(
            {"user_id": user_id},
            {"$set": payload}
        )
        return result.modified_count > 0

    async def update_portfolio_inc(self, user_id: ObjectId, inc_data: Dict[str, Any], set_data: Optional[Dict[str, Any]] = None) -> bool:
        """Atomically increment portfolio numeric fields with optional $set.
        Example inc_data: {"available_margin": -Decimal('100'), "utilized_margin": +Decimal('100')}
        """
        collection = self._get_collection()
        update: Dict[str, Any] = {"$inc": inc_data}
        if set_data:
            update["$set"] = set_data
        result = await collection.update_one({"user_id": user_id}, update)
        return result.modified_count > 0

    async def get_portfolio_by_id(self, portfolio_id: ObjectId) -> Optional[PortfolioInDB]:
        collection = self._get_collection()
        doc = await collection.find_one({"_id": portfolio_id})
        return PortfolioInDB(**doc) if doc else None
