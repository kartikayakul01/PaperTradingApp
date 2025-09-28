"""
Portfolio model definitions for MongoDB document structure.
"""
from typing import Optional
from pydantic import BaseModel, Field
from bson import ObjectId
from models.user import PyObjectId

class PortfolioInDB(BaseModel):
    """Portfolio document model for MongoDB"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId = Field(..., description="Reference to user document")
    available_margin: float = Field(..., description="Available margin amount")
    utilized_margin: float = Field(default=0, description="Currently utilized margin")
    total_pnl: float = Field(default=0, description="Total profit and loss")

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }

class PortfolioResponse(BaseModel):
    """Response model for portfolio data"""
    id: str
    user_id: str
    available_margin: float
    utilized_margin: float
    total_pnl: float
