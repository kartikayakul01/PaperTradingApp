"""
Trade watcher background service for automatic trade exit based on stop-loss and target prices.
"""
import asyncio
import logging
from typing import List, Dict, Any
from datetime import datetime
import os

from models.trade import TradeInDB, TradeType
from repositories.trade_repository import TradeRepository
from core.redis_client import RedisClient
from services.trade_service import TradeService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TradeWatcher:
    """Background service to monitor trades and auto-exit based on price conditions."""
    
    def __init__(self):
        self.trade_repo = TradeRepository()
        self.redis_client = RedisClient()
        self.trade_service = TradeService()
        self.is_running = False
        self.update_interval = int(os.getenv("PRICE_UPDATE_INTERVAL", "5"))  # seconds
        self.enabled = os.getenv("TRADE_WATCHER_ENABLED", "true").lower() == "true"
        
    async def start(self):
        """Start the trade watcher background task."""
        if not self.enabled:
            logger.info("Trade watcher is disabled via configuration")
            return
            
        if self.is_running:
            logger.warning("Trade watcher is already running")
            return
            
        self.is_running = True
        logger.info(f"Starting trade watcher with {self.update_interval}s interval")
        
        try:
            while self.is_running:
                await self._monitor_trades()
                await asyncio.sleep(self.update_interval)
        except Exception as e:
            logger.error(f"Trade watcher error: {str(e)}")
            self.is_running = False
            raise
    
    async def stop(self):
        """Stop the trade watcher background task."""
        logger.info("Stopping trade watcher")
        self.is_running = False
    
    async def _monitor_trades(self):
        """Monitor all active trades and check for exit conditions."""
        try:
            # Get all active trades with price targets
            trades = await self.trade_repo.get_trades_for_price_monitoring()
            
            if not trades:
                logger.debug("No trades to monitor")
                return
                
            logger.debug(f"Monitoring {len(trades)} trades")
            
            # Group trades by symbol to minimize Redis calls
            trades_by_symbol = {}
            for trade in trades:
                if trade.symbol not in trades_by_symbol:
                    trades_by_symbol[trade.symbol] = []
                trades_by_symbol[trade.symbol].append(trade)
            
            # Check each symbol's price and evaluate trades
            for symbol, symbol_trades in trades_by_symbol.items():
                await self._check_symbol_trades(symbol, symbol_trades)
                
        except Exception as e:
            logger.error(f"Error monitoring trades: {str(e)}")
    
    async def _check_symbol_trades(self, symbol: str, trades: List[TradeInDB]):
        """Check trades for a specific symbol against current price."""
        try:
            # Get current price from Redis
            price_data = await self.redis_client.get_price(symbol)
            if not price_data or 'c' not in price_data:
                logger.warning(f"No price data available for {symbol}")
                return
                
            current_price = float(price_data['c'])
            logger.debug(f"Current price for {symbol}: {current_price}")
            
            # Check each trade for exit conditions
            trades_to_exit = []
            for trade in trades:
                exit_reason = self._should_exit_trade(trade, current_price)
                if exit_reason:
                    trades_to_exit.append((trade, exit_reason))
            
            # Exit trades that meet conditions
            if trades_to_exit:
                await self._exit_trades(trades_to_exit, current_price)
                
        except Exception as e:
            logger.error(f"Error checking trades for {symbol}: {str(e)}")
    
    def _should_exit_trade(self, trade: TradeInDB, current_price: float) -> str:
        """
        Check if a trade should be exited based on current price.
        
        Args:
            trade: Trade to check
            current_price: Current market price
            
        Returns:
            Exit reason string if trade should be exited, None otherwise
        """
        if trade.trade_type == TradeType.BUY:
            # For BUY trades:
            # - Exit if current price <= stop_loss (loss)
            # - Exit if current price >= target_price (profit)
            if trade.stop_loss and current_price <= trade.stop_loss:
                return f"stop_loss_hit (price: {current_price} <= stop_loss: {trade.stop_loss})"
            if trade.target_price and current_price >= trade.target_price:
                return f"target_price_hit (price: {current_price} >= target_price: {trade.target_price})"
                
        else:  # TradeType.SELL
            # For SELL trades:
            # - Exit if current price >= stop_loss (loss)
            # - Exit if current price <= target_price (profit)
            if trade.stop_loss and current_price >= trade.stop_loss:
                return f"stop_loss_hit (price: {current_price} >= stop_loss: {trade.stop_loss})"
            if trade.target_price and current_price <= trade.target_price:
                return f"target_price_hit (price: {current_price} <= target_price: {trade.target_price})"
        
        return None
    
    async def _exit_trades(self, trades_to_exit: List[tuple], current_price: float):
        """
        Exit multiple trades that have hit their conditions.
        
        Args:
            trades_to_exit: List of (trade, reason) tuples
            current_price: Current market price to use for exit
        """
        for trade, reason in trades_to_exit:
            try:
                logger.info(f"Auto-exiting trade {trade.id} for {trade.symbol}: {reason}")
                
                # Use trade service to exit the trade
                result = await self.trade_service.exit_trade(trade.id, current_price)
                
                if result["success"]:
                    pnl = result["trade"].pnl if "trade" in result else 0
                    logger.info(f"Successfully auto-exited trade {trade.id}: PnL = {pnl}")
                else:
                    logger.error(f"Failed to auto-exit trade {trade.id}: {result.get('message', 'Unknown error')}")
                    
            except Exception as e:
                logger.error(f"Error auto-exiting trade {trade.id}: {str(e)}")
    
    async def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the trade watcher.
        
        Returns:
            Dictionary with watcher status information
        """
        try:
            # Get count of trades being monitored
            # Use a fresh repository instance so test patches (patching TradeRepository) apply
            monitored_trades = await TradeRepository().get_trades_for_price_monitoring()
            
            return {
                "enabled": self.enabled,
                "running": self.is_running,
                "update_interval_seconds": self.update_interval,
                "monitored_trades_count": len(monitored_trades),
                "last_check": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting watcher status: {str(e)}")
            return {
                "enabled": self.enabled,
                "running": self.is_running,
                "update_interval_seconds": self.update_interval,
                "monitored_trades_count": 0,
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }

# Global instance for the background task
_trade_watcher_instance = None

async def get_trade_watcher() -> TradeWatcher:
    """Get the global trade watcher instance."""
    global _trade_watcher_instance
    if _trade_watcher_instance is None:
        _trade_watcher_instance = TradeWatcher()
    return _trade_watcher_instance

async def start_trade_watcher():
    """Start the global trade watcher background task."""
    watcher = await get_trade_watcher()
    if not watcher.is_running:
        # Start the watcher in the background
        asyncio.create_task(watcher.start())
        logger.info("Trade watcher background task started")

async def stop_trade_watcher():
    """Stop the global trade watcher background task."""
    watcher = await get_trade_watcher()
    await watcher.stop()
    logger.info("Trade watcher background task stopped")

async def get_watcher_status() -> Dict[str, Any]:
    """Get the status of the trade watcher."""
    watcher = await get_trade_watcher()
    return await watcher.get_status()
