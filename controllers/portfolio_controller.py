"""
Portfolio controller for handling portfolio-related API endpoints.
"""
import logging
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.responses import JSONResponse
from typing import Dict, Any
from bson import ObjectId

from middleware.auth_middleware import get_current_user
from repositories.portfolio_repository import PortfolioRepository
from models.portfolio import PortfolioResponse

# Configure logging
logger = logging.getLogger(__name__)

# Create router
portfolio_router = APIRouter()

# Initialize repository
portfolio_repo = PortfolioRepository()

@portfolio_router.get("/", response_model=PortfolioResponse)
async def get_user_portfolio(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get the current user's portfolio information.
    
    Returns:
        Portfolio data for the authenticated user
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} requesting portfolio data")
        
        # Convert client_id to ObjectId for database query
        user_object_id = ObjectId(current_user['client_id'])
        
        # Get portfolio from database
        portfolio = await portfolio_repo.get_portfolio_by_user_id(user_object_id)
        
        if not portfolio:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Portfolio not found for user"
            )
        
        # Convert to response model
        portfolio_response = PortfolioResponse(
            id=str(portfolio.id),
            user_id=str(portfolio.user_id),
            available_margin=portfolio.available_margin,
            utilized_margin=portfolio.utilized_margin,
            total_pnl=portfolio.total_pnl
        )
        
        return portfolio_response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting portfolio for user {current_user['email']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@portfolio_router.put("/margin")
async def update_margin(
    margin_data: Dict[str, float],
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update portfolio margin information.
    
    Args:
        margin_data: Dictionary containing margin updates
        
    Returns:
        Success message
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} updating portfolio margin")
        
        # Validate margin data
        if "available_margin" not in margin_data and "utilized_margin" not in margin_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one margin field (available_margin or utilized_margin) must be provided"
            )
        
        # Convert client_id to ObjectId for database query
        user_object_id = ObjectId(current_user['client_id'])
        
        # Update portfolio in database
        success = await portfolio_repo.update_portfolio(user_object_id, margin_data)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Portfolio not found or update failed"
            )
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Portfolio margin updated successfully",
                "updated_fields": list(margin_data.keys())
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating portfolio margin for user {current_user['email']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@portfolio_router.put("/pnl")
async def update_pnl(
    pnl_data: Dict[str, float],
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update portfolio P&L information.
    
    Args:
        pnl_data: Dictionary containing P&L updates
        
    Returns:
        Success message
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} updating portfolio P&L")
        
        # Validate P&L data
        if "total_pnl" not in pnl_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="total_pnl field is required"
            )
        
        # Convert client_id to ObjectId for database query
        user_object_id = ObjectId(current_user['client_id'])
        
        # Update portfolio in database
        success = await portfolio_repo.update_portfolio(user_object_id, pnl_data)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Portfolio not found or update failed"
            )
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Portfolio P&L updated successfully",
                "new_pnl": pnl_data["total_pnl"]
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating portfolio P&L for user {current_user['email']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@portfolio_router.get("/summary")
async def get_portfolio_summary(current_user: Dict[str, Any] = Depends(get_current_user)):
    """
    Get a summary of the user's portfolio including calculated metrics.
    
    Returns:
        Portfolio summary with calculated metrics
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} requesting portfolio summary")
        
        # Convert client_id to ObjectId for database query
        user_object_id = ObjectId(current_user['client_id'])
        
        # Get portfolio from database
        portfolio = await portfolio_repo.get_portfolio_by_user_id(user_object_id)
        
        if not portfolio:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Portfolio not found for user"
            )
        
        # Calculate additional metrics
        total_margin = portfolio.available_margin + portfolio.utilized_margin
        margin_utilization_percent = (portfolio.utilized_margin / total_margin * 100) if total_margin > 0 else 0
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "portfolio_summary": {
                    "user_id": str(portfolio.user_id),
                    "available_margin": portfolio.available_margin,
                    "utilized_margin": portfolio.utilized_margin,
                    "total_margin": total_margin,
                    "margin_utilization_percent": round(margin_utilization_percent, 2),
                    "total_pnl": portfolio.total_pnl,
                    "net_worth": portfolio.available_margin + portfolio.total_pnl
                }
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting portfolio summary for user {current_user['email']}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
