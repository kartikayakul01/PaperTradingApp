"""
FastAPI/Flask hybrid backend entry point for Paper Trading application.
"""
import logging
import threading
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.database import connect_to_mongo, close_mongo_connection
from core.socket import socketio, flask_app
from controllers.auth_controller import auth_router
from controllers.market_controller import market_router
from controllers.portfolio_controller import portfolio_router
from controllers.trade_controller import trade_router
from services.market_service import market_service
from services.trade_watcher import start_trade_watcher, stop_trade_watcher

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database connection events using lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    logger.info("Starting market data service...")
    market_service.start()
    logger.info("Starting trade watcher service...")
    await start_trade_watcher()
    
    yield
    
    # Shutdown
    await close_mongo_connection()
    logger.info("Stopping market data service...")
    market_service.stop()
    logger.info("Stopping trade watcher service...")
    await stop_trade_watcher()

# Create FastAPI app
app = FastAPI(
    title="Paper Trading API",
    description="Backend API for Paper Trading application with real-time market data",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure as needed for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(market_router, prefix="/market", tags=["Market Data"])
app.include_router(portfolio_router, prefix="/portfolio", tags=["Portfolio"])
app.include_router(trade_router, prefix="/trades", tags=["Trading"])

@app.get("/")
async def root():
    return {
        "message": "Paper Trading API is running",
        "features": [
            "User Authentication",
            "Real-time Market Data",
            "WebSocket Support",
            "Trading System",
            "Portfolio Management",
            "Automated Trade Monitoring"
        ],
        "websocket_url": "ws://localhost:5000/socket.io/",
        "market_status_url": "/market/status"
    }

def run_fastapi():
    """Run FastAPI server in a separate thread."""
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)

if __name__ == "__main__":
    # Start FastAPI in a separate thread
    fastapi_thread = threading.Thread(target=run_fastapi, daemon=True)
    fastapi_thread.start()
    
    logger.info("Starting Flask-SocketIO server on port 5000...")
    logger.info("FastAPI server running on port 8000...")
    logger.info("WebSocket available at ws://localhost:5000/socket.io/")
    
    # Run Flask-SocketIO server (this will block)
    socketio.run(flask_app, host="0.0.0.0", port=5000, debug=True)
