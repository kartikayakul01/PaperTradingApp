"""
Redis client initialization and configuration.
"""
import logging
import redis
from datetime import datetime
from typing import Optional, Dict, Any
from core.config import settings

# Configure logging
logger = logging.getLogger(__name__)

class RedisClient:
    """Redis client wrapper with size limit management."""
    
    def __init__(self):
        self.client: Optional[redis.Redis] = None
        self.max_keys = settings.REDIS_SIZE
        
    def connect(self):
        """Connect to Redis server."""
        try:
            self.client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            # Test connection
            self.client.ping()
            logger.info(f"Connected to Redis at {settings.REDIS_URL}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from Redis server."""
        if self.client:
            self.client.close()
            logger.info("Disconnected from Redis")
    
    def set_price(self, symbol: str, price: float) -> bool:
        """Set stock price in Redis with size limit management."""
        if not self.client:
            logger.error("Redis client not connected")
            return False
        
        try:
            # Check if we need to manage size limit
            current_keys = self.client.dbsize()
            
            # If we're at the limit and this is a new key, remove oldest key
            if current_keys >= self.max_keys and not self.client.exists(f"price:{symbol}"):
                self._remove_oldest_key()
            
            # Set the price with timestamp
            pipeline = self.client.pipeline()
            pipeline.hset(f"price:{symbol}", "price", str(price))
            pipeline.hset(f"price:{symbol}", "timestamp", str(int(datetime.now().timestamp())))
            pipeline.execute()
            
            logger.debug(f"Set price for {symbol}: ${price}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to set price for {symbol}: {e}")
            return False
    
    def get_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get stock price from Redis."""
        if not self.client:
            logger.error("Redis client not connected")
            return None
        
        try:
            price_data = self.client.hgetall(f"price:{symbol}")
            if price_data:
                return {
                    "symbol": symbol,
                    "price": float(price_data.get("price", 0)),
                    "timestamp": int(price_data.get("timestamp", 0))
                }
            return None
            
        except Exception as e:
            logger.error(f"Failed to get price for {symbol}: {e}")
            return None
    
    def get_all_prices(self) -> Dict[str, Dict[str, Any]]:
        """Get all stock prices from Redis."""
        if not self.client:
            logger.error("Redis client not connected")
            return {}
        
        try:
            prices = {}
            for key in self.client.scan_iter(match="price:*"):
                symbol = key.replace("price:", "")
                price_data = self.get_price(symbol)
                if price_data:
                    prices[symbol] = price_data
            
            return prices
            
        except Exception as e:
            logger.error(f"Failed to get all prices: {e}")
            return {}
    
    def delete_price(self, symbol: str) -> bool:
        """Delete stock price from Redis."""
        if not self.client:
            logger.error("Redis client not connected")
            return False
        
        try:
            result = self.client.delete(f"price:{symbol}")
            logger.debug(f"Deleted price for {symbol}")
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to delete price for {symbol}: {e}")
            return False
    
    def _remove_oldest_key(self):
        """Remove the oldest price key to maintain size limit."""
        try:
            # Get all price keys with their timestamps
            oldest_key = None
            oldest_timestamp = float('inf')
            
            for key in self.client.scan_iter(match="price:*"):
                timestamp_str = self.client.hget(key, "timestamp")
                if timestamp_str:
                    timestamp = int(timestamp_str)
                    if timestamp < oldest_timestamp:
                        oldest_timestamp = timestamp
                        oldest_key = key
            
            if oldest_key:
                self.client.delete(oldest_key)
                symbol = oldest_key.replace("price:", "")
                logger.info(f"Removed oldest price key for {symbol} to maintain size limit")
                
        except Exception as e:
            logger.error(f"Failed to remove oldest key: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get Redis statistics."""
        if not self.client:
            return {"connected": False}
        
        try:
            info = self.client.info()
            return {
                "connected": True,
                "total_keys": self.client.dbsize(),
                "max_keys": self.max_keys,
                "memory_usage": info.get("used_memory_human", "N/A"),
                "connected_clients": info.get("connected_clients", 0)
            }
        except Exception as e:
            logger.error(f"Failed to get Redis stats: {e}")
            return {"connected": False, "error": str(e)}

    # --- Concurrency helpers ---
    def acquire_lock(self, key: str, ttl: int = 10) -> bool:
        """Acquire a simple Redis lock with TTL using SET NX EX.
        Returns True if lock acquired, False otherwise.
        """
        if not self.client:
            logger.error("Redis client not connected")
            return False
        try:
            namespaced = f"lock:{key}"
            # Use a timestamp token; for simple use-cases we don't validate token on release
            result = self.client.set(namespaced, str(int(datetime.now().timestamp())), nx=True, ex=ttl)
            return bool(result)
        except Exception as e:
            logger.error(f"Failed to acquire lock {key}: {e}")
            return False

    def release_lock(self, key: str) -> bool:
        """Release a previously acquired lock. Returns True if removed."""
        if not self.client:
            logger.error("Redis client not connected")
            return False
        try:
            namespaced = f"lock:{key}"
            return self.client.delete(namespaced) > 0
        except Exception as e:
            logger.error(f"Failed to release lock {key}: {e}")
            return False

# Global Redis client instance
redis_client = RedisClient()
