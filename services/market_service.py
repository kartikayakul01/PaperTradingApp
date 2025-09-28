"""
Market data service for handling Finnhub WebSocket connections and price updates.
"""
import asyncio
import json
import logging
import threading
import time
import websocket
from datetime import datetime
from typing import Set, Dict, Any, Optional
from core.config import settings
from core.redis_client import redis_client
from core.socket import broadcast_price_update

# Configure logging
logger = logging.getLogger(__name__)

class MarketDataService:
    """Service for managing market data from Finnhub WebSocket API."""
    
    def __init__(self):
        self.ws: Optional[websocket.WebSocketApp] = None
        self.subscribed_symbols: Set[str] = set()
        self.is_connected = False
        self.is_running = False
        self.polling_thread: Optional[threading.Thread] = None
        self.websocket_thread: Optional[threading.Thread] = None
        
    def start(self):
        """Start the market data service."""
        if self.is_running:
            logger.warning("Market data service is already running")
            return
        
        if not settings.FINNHUB_TOKEN:
            logger.error("FINNHUB_TOKEN not configured")
            return
        
        # Connect to Redis
        if not redis_client.connect():
            logger.error("Failed to connect to Redis")
            return
        
        self.is_running = True
        
        # Start WebSocket connection in a separate thread
        self.websocket_thread = threading.Thread(target=self._start_websocket, daemon=True)
        self.websocket_thread.start()
        
        # Start polling thread
        self.polling_thread = threading.Thread(target=self._start_polling, daemon=True)
        self.polling_thread.start()
        
        logger.info("Market data service started")
    
    def stop(self):
        """Stop the market data service."""
        self.is_running = False
        
        if self.ws:
            self.ws.close()
        
        redis_client.disconnect()
        logger.info("Market data service stopped")
    
    def subscribe_symbol(self, symbol: str) -> bool:
        """Subscribe to a symbol for real-time updates."""
        if not self.is_connected:
            logger.warning(f"Cannot subscribe to {symbol}: WebSocket not connected")
            return False
        
        if symbol in self.subscribed_symbols:
            logger.info(f"Already subscribed to {symbol}")
            return True
        
        try:
            # Send subscription message to Finnhub
            subscribe_msg = {
                "type": "subscribe",
                "symbol": symbol
            }
            self.ws.send(json.dumps(subscribe_msg))
            self.subscribed_symbols.add(symbol)
            logger.info(f"Subscribed to {symbol}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to subscribe to {symbol}: {e}")
            return False
    
    def unsubscribe_symbol(self, symbol: str) -> bool:
        """Unsubscribe from a symbol."""
        if not self.is_connected or symbol not in self.subscribed_symbols:
            return True
        
        try:
            # Send unsubscription message to Finnhub
            unsubscribe_msg = {
                "type": "unsubscribe",
                "symbol": symbol
            }
            self.ws.send(json.dumps(unsubscribe_msg))
            self.subscribed_symbols.discard(symbol)
            logger.info(f"Unsubscribed from {symbol}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to unsubscribe from {symbol}: {e}")
            return False
    
    def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get current price for a symbol from Redis."""
        return redis_client.get_price(symbol)
    
    def get_all_prices(self) -> Dict[str, Dict[str, Any]]:
        """Get all current prices from Redis."""
        return redis_client.get_all_prices()
    
    def get_subscribed_symbols(self) -> Set[str]:
        """Get currently subscribed symbols."""
        return self.subscribed_symbols.copy()
    
    def is_websocket_connected(self) -> bool:
        """Check if WebSocket is connected."""
        return self.is_connected
    
    def _start_websocket(self):
        """Start WebSocket connection to Finnhub."""
        websocket_url = f"wss://ws.finnhub.io?token={settings.FINNHUB_TOKEN}"
        
        def on_message(ws, message):
            try:
                data = json.loads(message)
                if data.get("type") == "trade":
                    # Handle trade data
                    trades = data.get("data", [])
                    for trade in trades:
                        symbol = trade.get("s")
                        price = trade.get("p")
                        timestamp = trade.get("t")
                        
                        if symbol and price:
                            # Store in Redis
                            redis_client.set_price(symbol, price)
                            
                            # Broadcast to SocketIO clients
                            broadcast_price_update(
                                symbol=symbol,
                                price=price,
                                timestamp=datetime.fromtimestamp(timestamp/1000).isoformat() if timestamp else None
                            )
                            
                            logger.debug(f"Updated price for {symbol}: ${price}")
                            
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
        
        def on_error(ws, error):
            error_str = str(error)
            if "429" in error_str or "Too Many Requests" in error_str:
                logger.warning(f"Finnhub API rate limit exceeded: {error}")
                logger.info("Will retry connection in 60 seconds...")
                self.is_connected = False
            else:
                logger.error(f"WebSocket error: {error}")
                self.is_connected = False
        
        def on_close(ws, close_status_code, close_msg):
            logger.warning("WebSocket connection closed")
            self.is_connected = False
            
            # Attempt to reconnect if service is still running
            if self.is_running:
                # Use longer delay for rate limit errors
                delay = 60 if "429" in str(close_msg) or "Too Many Requests" in str(close_msg) else 5
                logger.info(f"Attempting to reconnect WebSocket in {delay} seconds...")
                time.sleep(delay)
                if self.is_running:
                    self._start_websocket()
        
        def on_open(ws):
            logger.info("WebSocket connection opened")
            self.is_connected = True
            
            # Resubscribe to all symbols
            for symbol in self.subscribed_symbols.copy():
                self.subscribe_symbol(symbol)
        
        # Create WebSocket connection
        self.ws = websocket.WebSocketApp(
            websocket_url,
            on_open=on_open,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close
        )
        
        # Run WebSocket
        self.ws.run_forever()
    
    def _start_polling(self):
        """Start polling thread for periodic updates."""
        logger.info(f"Starting polling with {settings.UPDATE_INTERVAL} second intervals")
        
        while self.is_running:
            try:
                # Get all current prices and broadcast updates
                all_prices = redis_client.get_all_prices()
                
                for symbol, price_data in all_prices.items():
                    broadcast_price_update(
                        symbol=symbol,
                        price=price_data["price"],
                        timestamp=datetime.fromtimestamp(price_data["timestamp"]).isoformat()
                    )
                
                if all_prices:
                    logger.debug(f"Broadcasted {len(all_prices)} price updates")
                
                # Wait for next update interval
                time.sleep(settings.UPDATE_INTERVAL)
                
            except Exception as e:
                logger.error(f"Error in polling thread: {e}")
                time.sleep(settings.UPDATE_INTERVAL)

# Global market data service instance
market_service = MarketDataService()
