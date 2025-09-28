"""
Portfolio controller for handling portfolio-related API endpoints.
"""
import logging
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.responses import JSONResponse
from typing import Dict, Any
from pydantic import BaseModel, Field

from middleware.auth_middleware import get_current_user, require_role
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
        
        # Use string client_id directly for repository (tests use simple strings)
        user_id = current_user['client_id']
        
        # Get portfolio from database
        portfolio = await portfolio_repo.get_portfolio_by_user_id(user_id)
        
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
        
        # Use string client_id directly
        user_id = current_user['client_id']
        
        # Update portfolio in database
        success = await portfolio_repo.update_portfolio(user_id, margin_data)
        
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
        
        # Use string client_id directly
        user_id = current_user['client_id']
        
        # Update portfolio in database
        success = await portfolio_repo.update_portfolio(user_id, pnl_data)
        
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
        
        # Use string client_id directly for repository (tests use simple strings)
        user_id = current_user['client_id']
        
        # Get portfolio from database
        portfolio = await portfolio_repo.get_portfolio_by_user_id(user_id)
        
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

class PortfolioCreateRequest(BaseModel):
    """Request model for creating a portfolio"""
    user_id: str = Field(..., min_length=1)
    initial_amount: float = Field(..., gt=0)

@portfolio_router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    portfolio_data: PortfolioCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Create a new portfolio manually.
    
    Args:
        portfolio_data: Portfolio creation request data
        current_user: Authenticated user data from JWT token
        
    Returns:
        Created portfolio information
        
    Raises:
        HTTPException: If portfolio creation fails
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} creating portfolio for user_id: {portfolio_data.user_id}")
        
        # Check if portfolio already exists for the user
        user_id = portfolio_data.user_id
        existing_portfolio = await portfolio_repo.get_portfolio_by_user_id(user_id)
        
        if existing_portfolio:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Portfolio already exists for this user"
            )
        
        # Create portfolio document
        portfolio_doc = {
            "user_id": user_id,
            "available_margin": portfolio_data.initial_amount,
            "utilized_margin": 0,
            "total_pnl": 0
        }
        
        # Insert portfolio into database
        portfolio_id = await portfolio_repo.create_portfolio(portfolio_doc)
        
        return JSONResponse(
            status_code=201,
            content={
                "status": "success",
                "message": "Portfolio created successfully",
                "portfolio_id": str(portfolio_id),
                "user_id": portfolio_data.user_id,
                "initial_amount": portfolio_data.initial_amount
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating portfolio for user_id {portfolio_data.user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during portfolio creation"
        )

@portfolio_router.get("/{user_id}", response_model=PortfolioResponse)
async def get_portfolio_by_user_id(
    user_id: str,
    current_user: Dict[str, Any] = Depends(require_role("admin"))
):
    """
    Get portfolio by user ID (admin-only endpoint).
    
    Args:
        user_id: Target user's ID
        current_user: Authenticated admin user data from JWT token
        
    Returns:
        Portfolio data for the specified user
        
    Raises:
        HTTPException: If portfolio not found or access denied
    """
    try:
        # Log admin access
        logger.info(f"Admin {current_user['email']} requesting portfolio for user_id: {user_id}")
        
        # Use provided user_id string directly
        portfolio = await portfolio_repo.get_portfolio_by_user_id(user_id)
        
        if not portfolio:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Portfolio not found for user_id: {user_id}"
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
        logger.error(f"Error getting portfolio for user_id {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
