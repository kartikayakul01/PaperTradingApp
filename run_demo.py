#!/usr/bin/env python3
"""
Demo mode runner - runs the application without Finnhub WebSocket for testing.
"""
import os
import sys
import threading
import time
import random
import logging
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.redis_client import redis_client
from core.socket import socketio, flask_app, broadcast_price_update

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DemoMarketService:
    """Demo market service that generates fake price data."""
    
    def __init__(self):
        self.is_running = False
        self.demo_symbols = ["AAPL", "TSLA", "MSFT", "GOOGL", "AMZN"]
        self.prices = {
            "AAPL": 150.0,
            "TSLA": 250.0,
            "MSFT": 300.0,
            "GOOGL": 2500.0,
            "AMZN": 3200.0
        }
        
    def start(self):
        """Start the demo service."""
        if self.is_running:
            return
            
        # Connect to Redis
        if not redis_client.connect():
            logger.error("Failed to connect to Redis")
            return
            
        self.is_running = True
        
        # Start demo price generation
        demo_thread = threading.Thread(target=self._generate_demo_prices, daemon=True)
        demo_thread.start()
        
        logger.info("Demo market service started")
    
    def stop(self):
        """Stop the demo service."""
        self.is_running = False
        redis_client.disconnect()
        logger.info("Demo market service stopped")
    
    def _generate_demo_prices(self):
        """Generate fake price updates."""
        while self.is_running:
            try:
                # Update prices for all demo symbols
                for symbol in self.demo_symbols:
                    # Generate random price movement (-2% to +2%)
                    current_price = self.prices[symbol]
                    change_percent = random.uniform(-0.02, 0.02)
                    new_price = current_price * (1 + change_percent)
                    new_price = round(new_price, 2)
                    
                    # Update stored price
                    self.prices[symbol] = new_price
                    
                    # Store in Redis
                    redis_client.set_price(symbol, new_price)
                    
                    # Broadcast to WebSocket clients
                    broadcast_price_update(
                        symbol=symbol,
                        price=new_price,
                        timestamp=datetime.now().isoformat()
                    )
                    
                    logger.info(f"Demo price update: {symbol} = ${new_price}")
                
                # Wait before next update
                time.sleep(3)
                
            except Exception as e:
                logger.error(f"Error in demo price generation: {e}")
                time.sleep(3)

def main():
    """Main function to run demo mode."""
    print("🎯 Paper Trading Demo Mode")
    print("="*50)
    print("This mode runs without Finnhub API - generates fake price data")
    print("="*50)
    
    # Create demo service
    demo_service = DemoMarketService()
    
    try:
        # Start demo service
        demo_service.start()
        
        print("🚀 Starting Flask-SocketIO server on port 5000...")
        print("🔌 WebSocket available at ws://localhost:5000/socket.io/")
        print("📊 Demo symbols: AAPL, TSLA, MSFT, GOOGL, AMZN")
        print("💡 Price updates every 3 seconds")
        print("\nPress Ctrl+C to stop")
        print("="*50)
        
        # Run Flask-SocketIO server
        socketio.run(flask_app, host="0.0.0.0", port=5000, debug=False)
        
    except KeyboardInterrupt:
        print("\n🛑 Demo stopped by user")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
    finally:
        demo_service.stop()

if __name__ == "__main__":
    main()
