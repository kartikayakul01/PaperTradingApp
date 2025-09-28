"""
Market data controller for handling market-related API endpoints.
"""
import logging
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse
from typing import Dict, Any, Optional
from services.market_service import market_service
from core.redis_client import redis_client
from middleware.auth_middleware import get_current_user

# Configure logging
logger = logging.getLogger(__name__)

# Create router
market_router = APIRouter()

@market_router.get("/live/{symbol}")
async def get_live_price(symbol: str, current_user: Dict[str, Any] = Depends(get_current_user)) -> JSONResponse:
    """
    Get live price for a specific symbol.
    
    Args:
        symbol: Stock symbol (e.g., BINANCE:BTCUSDT, AAPL)
    
    Returns:
        JSON response with symbol and current price
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} requesting live price for {symbol}")
        
        # Normalize symbol to uppercase
        symbol = symbol.upper()
        
        # Check if symbol is already subscribed and has data in Redis
        current_price = market_service.get_current_price(symbol)
        
        if not current_price:
            # Symbol not subscribed yet, subscribe to it
            if market_service.subscribe_symbol(symbol):
                logger.info(f"Subscribed to new symbol: {symbol}")
                
                # Return a response indicating subscription started
                return JSONResponse(
                    status_code=202,
                    content={
                        "symbol": symbol,
                        "status": "subscribed",
                        "message": "Subscription started, price data will be available shortly",
                        "price": None,
                        "timestamp": None
                    }
                )
            else:
                raise HTTPException(
                    status_code=503,
                    detail="Failed to subscribe to symbol. WebSocket may not be connected."
                )
        
        # Return current price data
        return JSONResponse(
            status_code=200,
            content={
                "symbol": symbol,
                "status": "active",
                "price": current_price["price"],
                "timestamp": current_price["timestamp"]
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting live price for {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@market_router.get("/prices")
async def get_all_prices(current_user: Dict[str, Any] = Depends(get_current_user)) -> JSONResponse:
    """
    Get all currently tracked prices.
    
    Returns:
        JSON response with all symbol prices
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} requesting all prices")
        
        all_prices = market_service.get_all_prices()
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "count": len(all_prices),
                "prices": all_prices
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting all prices: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@market_router.get("/subscriptions")
async def get_subscriptions(current_user: Dict[str, Any] = Depends(get_current_user)) -> JSONResponse:
    """
    Get currently subscribed symbols.
    
    Returns:
        JSON response with subscribed symbols
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} requesting subscriptions")
        
        subscribed_symbols = list(market_service.get_subscribed_symbols())
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "count": len(subscribed_symbols),
                "subscribed_symbols": subscribed_symbols
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting subscriptions: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@market_router.delete("/subscriptions/{symbol}")
async def unsubscribe_symbol(symbol: str, current_user: Dict[str, Any] = Depends(get_current_user)) -> JSONResponse:
    """
    Unsubscribe from a symbol.
    
    Args:
        symbol: Stock symbol to unsubscribe from
    
    Returns:
        JSON response confirming unsubscription
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} unsubscribing from {symbol}")
        
        symbol = symbol.upper()
        
        if market_service.unsubscribe_symbol(symbol):
            # Also remove from Redis
            redis_client.delete_price(symbol)
            
            return JSONResponse(
                status_code=200,
                content={
                    "symbol": symbol,
                    "status": "unsubscribed",
                    "message": f"Successfully unsubscribed from {symbol}"
                }
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to unsubscribe from {symbol}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error unsubscribing from {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@market_router.get("/status")
async def get_market_status(current_user: Dict[str, Any] = Depends(get_current_user)) -> JSONResponse:
    """
    Get market data service status.
    
    Returns:
        JSON response with service status information
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} requesting market status")
        
        redis_stats = redis_client.get_stats()
        
        status_info = {
            "websocket_connected": market_service.is_websocket_connected(),
            "subscribed_symbols_count": len(market_service.get_subscribed_symbols()),
            "redis_connected": redis_stats.get("connected", False),
            "redis_keys": redis_stats.get("total_keys", 0),
            "redis_max_keys": redis_stats.get("max_keys", 0),
            "redis_memory_usage": redis_stats.get("memory_usage", "N/A"),
            "service_running": market_service.is_running
        }
        
        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "market_service": status_info
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting market status: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@market_router.post("/subscribe/{symbol}")
async def subscribe_to_symbol(symbol: str, current_user: Dict[str, Any] = Depends(get_current_user)) -> JSONResponse:
    """
    Manually subscribe to a symbol.
    
    Args:
        symbol: Stock symbol to subscribe to
    
    Returns:
        JSON response confirming subscription
    """
    try:
        # Log authenticated user access
        logger.info(f"User {current_user['email']} subscribing to {symbol}")
        
        symbol = symbol.upper()
        
        if market_service.subscribe_symbol(symbol):
            return JSONResponse(
                status_code=200,
                content={
                    "symbol": symbol,
                    "status": "subscribed",
                    "message": f"Successfully subscribed to {symbol}"
                }
            )
        else:
            raise HTTPException(
                status_code=503,
                detail="Failed to subscribe to symbol. WebSocket may not be connected."
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error subscribing to {symbol}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
