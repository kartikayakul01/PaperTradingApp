"""
Trade controller with FastAPI routers for trade operations.
"""
from fastapi import APIRouter, HTTPException, status, Depends, Body
from typing import List, Optional, Dict, Any
from pydantic import ValidationError

from models.trade import (
    TradeCreateRequest, TradeResponse, TradeExitRequest,
    TradePerformanceResponse, TradeStatus
)
from services.trade_service import TradeService
import services.trade_watcher as trade_watcher
from middleware.auth_middleware import get_current_user
import inspect

trade_router = APIRouter()
trade_service = TradeService()

@trade_router.post("/create", status_code=status.HTTP_201_CREATED, response_model=TradeResponse)
async def create_trade(
    trade_data: Dict[str, Any] = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Create a new trade with margin validation.
    
    Args:
        trade_data: Trade creation request data
        current_user: Authenticated user data from JWT token
        
    Returns:
        Created trade data
        
    Raises:
        HTTPException: If validation fails or trade creation encounters an error
    """
    try:
        user_id = current_user["client_id"]
        print(f"Creating trade for user {current_user['email']} (ID: {user_id})")
        # Manually validate payload to return 400 (tests expect 400, not 422)
        try:
            validated = TradeCreateRequest(**trade_data)
        except ValidationError as e:
            error_details = []
            for error in e.errors():
                field = error["loc"][-1] if error["loc"] else "unknown"
                message = error["msg"]
                error_details.append(f"{field}: {message}")
            print(f"Trade creation validation error for user {current_user['email']}: {', '.join(error_details)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "Validation failed",
                    "errors": error_details
                }
            )

        # Additional business validation (stop_loss/target vs entry) to avoid DB on invalid cases
        if "entry_price" in trade_data and "trade_type" in trade_data:
            tp = trade_data.get("trade_type")
            entry = trade_data.get("entry_price")
            sl = trade_data.get("stop_loss")
            tgt = trade_data.get("target_price")
            if sl is not None:
                if tp == "BUY" and sl >= entry:
                    raise HTTPException(status_code=400, detail={"message": "Validation failed", "errors": ["stop_loss: Stop loss for BUY must be less than entry price"]})
                if tp == "SELL" and sl <= entry:
                    raise HTTPException(status_code=400, detail={"message": "Validation failed", "errors": ["stop_loss: Stop loss for SELL must be greater than entry price"]})
            if tgt is not None:
                if tp == "BUY" and tgt <= entry:
                    raise HTTPException(status_code=400, detail={"message": "Validation failed", "errors": ["target_price: Target price for BUY must be greater than entry price"]})
                if tp == "SELL" and tgt >= entry:
                    raise HTTPException(status_code=400, detail={"message": "Validation failed", "errors": ["target_price: Target price for SELL must be less than entry price"]})

        # Call the trade service to create trade
        svc_call = trade_service.create_trade(user_id, validated)
        result = await svc_call if inspect.isawaitable(svc_call) else svc_call
        
        if result["success"]:
            return result["trade"]
        else:
            raise HTTPException(
                status_code=result["status_code"],
                detail=result["message"]
            )
            
    
    except HTTPException as he:
        # Propagate HTTP errors from service or manual validation
        raise he
    except Exception as e:
        print(f"Trade creation failed for user {current_user['email']}: {str(e)}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during trade creation"
        )

@trade_router.post("/exit/{trade_id}", status_code=status.HTTP_200_OK, response_model=TradeResponse)
async def exit_trade(
    trade_id: str,
    exit_data: TradeExitRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Manually exit a trade.
    
    Args:
        trade_id: ID of the trade to exit
        exit_data: Exit request data (optional manual exit price)
        current_user: Authenticated user data from JWT token
        
    Returns:
        Updated trade data with exit information
        
    Raises:
        HTTPException: If trade not found or exit fails
    """
    try:
        user_id = current_user["client_id"]
        print(f"Exiting trade {trade_id} for user {current_user['email']} (ID: {user_id})")
        
        # Call the trade service to exit trade
        # Manually validate to avoid 422
        try:
            validated = TradeExitRequest(**exit_data.model_dump())
        except ValidationError as e:
            raise HTTPException(status_code=400, detail="Validation failed")

        svc_call = trade_service.exit_trade(trade_id, validated.exit_price, user_id)
        result = await svc_call if inspect.isawaitable(svc_call) else svc_call
        
        if result["success"]:
            return result["trade"]
        else:
            raise HTTPException(
                status_code=result["status_code"],
                detail=result["message"]
            )
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"Trade exit failed for trade {trade_id}, user {current_user['email']}: {str(e)}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during trade exit"
        )

@trade_router.post("/exit-all", status_code=status.HTTP_200_OK)
async def exit_all_trades(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Exit all active trades for the current user.
    
    Args:
        current_user: Authenticated user data from JWT token
        
    Returns:
        Summary of exit operations
        
    Raises:
        HTTPException: If exit operations fail
    """
    try:
        user_id = current_user["client_id"]
        print(f"Exiting all trades for user {current_user['email']} (ID: {user_id})")
        
        # Call the trade service to exit all trades
        svc_call = trade_service.exit_all_trades(user_id)
        result = await svc_call if inspect.isawaitable(svc_call) else svc_call
        
        if result["success"]:
            return {
                "message": result["message"],
                "trades_exited": result["trades_exited"],
                "trades_failed": result.get("trades_failed", 0),
                "total_pnl": result.get("total_pnl", 0)
            }
        else:
            raise HTTPException(
                status_code=result["status_code"],
                detail=result["message"]
            )
            
    except Exception as e:
        print(f"Exit all trades failed for user {current_user['email']}: {str(e)}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during bulk trade exit"
        )

@trade_router.get("/performance", status_code=status.HTTP_200_OK)
async def get_performance(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get trading performance metrics for the current user.
    
    Args:
        current_user: Authenticated user data from JWT token
        
    Returns:
        Trading performance metrics
        
    Raises:
        HTTPException: If performance data retrieval fails
    """
    try:
        user_id = current_user["client_id"]
        print(f"Getting performance for user {current_user['email']} (ID: {user_id})")
        
        # Call the trade service to get performance
        svc_call = trade_service.get_performance(user_id)
        result = await svc_call if inspect.isawaitable(svc_call) else svc_call
        
        if result["success"]:
            return result["performance"]
        else:
            raise HTTPException(
                status_code=result["status_code"],
                detail=result["message"]
            )
            
    except Exception as e:
        print(f"Get performance failed for user {current_user['email']}: {str(e)}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error getting performance data"
        )

@trade_router.get("/", status_code=status.HTTP_200_OK, response_model=List[TradeResponse])
async def get_trades(
    status_filter: Optional[TradeStatus] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get trades for the current user, optionally filtered by status.
    
    Args:
        status_filter: Optional status filter (ACTIVE or CLOSED)
        current_user: Authenticated user data from JWT token
        
    Returns:
        List of user's trades
        
    Raises:
        HTTPException: If trade retrieval fails
    """
    try:
        user_id = current_user["client_id"]
        print(f"Getting trades for user {current_user['email']} (ID: {user_id}), status: {status_filter}")
        
        # Call the trade service to get trades
        svc_call = trade_service.get_user_trades(user_id, status_filter)
        result = await svc_call if inspect.isawaitable(svc_call) else svc_call
        
        if result["success"]:
            return result["trades"]
        else:
            raise HTTPException(
                status_code=result["status_code"],
                detail=result["message"]
            )
            
    except Exception as e:
        print(f"Get trades failed for user {current_user['email']}: {str(e)}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error getting trades"
        )

@trade_router.get("/watcher/status", status_code=status.HTTP_200_OK)
async def get_watcher_status_endpoint(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get the status of the trade watcher background service.
    
    Args:
        current_user: Authenticated user data from JWT token
        
    Returns:
        Trade watcher status information
        
    Raises:
        HTTPException: If status retrieval fails
    """
    try:
        print(f"Getting watcher status for user {current_user['email']}")
        
        # Get watcher status
        status_info = await trade_watcher.get_watcher_status()
        
        return {
            "message": "Trade watcher status retrieved successfully",
            "status": status_info
        }
            
    except Exception as e:
        print(f"Get watcher status failed: {str(e)}")
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error getting watcher status"
        )
