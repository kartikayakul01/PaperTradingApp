"""
Comprehensive tests for trade endpoints.
"""
import pytest
import asyncio
from httpx import AsyncClient
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from bson import ObjectId
from datetime import datetime

from main import app
from models.trade import TradeType, TradeStatus, TradeInDB
from models.portfolio import PortfolioInDB
from utils.security import create_jwt_token

# Test client
client = TestClient(app)

# Test data
TEST_USER_DATA = {
    "client_id": "test_user_123",
    "email": "test@example.com",
    "role": "user"
}

TEST_ADMIN_DATA = {
    "client_id": "admin_123",
    "email": "admin@example.com",
    "role": "admin"
}

TEST_PORTFOLIO = PortfolioInDB(
    id="507f1f77bcf86cd799439011",
    user_id="test_user_123",
    available_margin=10000.0,
    utilized_margin=0.0,
    total_pnl=0.0
)

TEST_TRADE = TradeInDB(
    id="507f1f77bcf86cd799439012",
    portfolio_id="507f1f77bcf86cd799439011",
    symbol="AAPL",
    trade_type=TradeType.BUY,
    quantity=10,
    entry_price=150.0,
    margin_used=1500.0,
    stop_loss=140.0,
    target_price=160.0,
    status=TradeStatus.ACTIVE,
    created_at=datetime.utcnow(),
    pnl=0.0
)

def get_test_token(user_data=None):
    """Generate test JWT token."""
    if user_data is None:
        user_data = TEST_USER_DATA
    return create_jwt_token(user_data)

def get_auth_headers(user_data=None):
    """Get authorization headers for test requests."""
    token = get_test_token(user_data)
    return {"Authorization": f"Bearer {token}"}

class TestTradeEndpoints:
    """Test class for trade endpoints."""

    @pytest.mark.asyncio
    async def test_create_trade_success(self):
        """Test successful trade creation."""
        trade_data = {
            "symbol": "AAPL",
            "trade_type": "BUY",
            "quantity": 10,
            "entry_price": 150.0,
            "stop_loss": 140.0,
            "target_price": 160.0
        }

        with patch('services.trade_service.TradeService.create_trade') as mock_create:
            mock_create.return_value = {
                "success": True,
                "trade": TEST_TRADE,
                "status_code": 201
            }

            response = client.post(
                "/trades/create",
                json=trade_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 201
            assert response.json()["symbol"] == "AAPL"
            assert response.json()["trade_type"] == "BUY"
            assert response.json()["quantity"] == 10
            mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_trade_insufficient_margin(self):
        """Test trade creation with insufficient margin."""
        trade_data = {
            "symbol": "AAPL",
            "trade_type": "BUY",
            "quantity": 100,
            "entry_price": 150.0
        }

        with patch('services.trade_service.TradeService.create_trade') as mock_create:
            mock_create.return_value = {
                "success": False,
                "message": "Insufficient margin. Required: 15000.0, Available: 10000.0",
                "status_code": 400
            }

            response = client.post(
                "/trades/create",
                json=trade_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 400
            assert "Insufficient margin" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_create_trade_validation_error(self):
        """Test trade creation with validation errors."""
        trade_data = {
            "symbol": "",  # Invalid empty symbol
            "trade_type": "BUY",
            "quantity": -5,  # Invalid negative quantity
            "entry_price": 150.0
        }

        response = client.post(
            "/trades/create",
            json=trade_data,
            headers=get_auth_headers()
        )

        assert response.status_code == 400
        assert "Validation failed" in response.json()["detail"]["message"]

    @pytest.mark.asyncio
    async def test_create_trade_unauthorized(self):
        """Test trade creation without authentication."""
        trade_data = {
            "symbol": "AAPL",
            "trade_type": "BUY",
            "quantity": 10,
            "entry_price": 150.0
        }

        response = client.post("/trades/create", json=trade_data)
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_exit_trade_success(self):
        """Test successful trade exit."""
        exit_data = {"exit_price": 155.0}
        
        updated_trade = TEST_TRADE.model_copy()
        updated_trade.status = TradeStatus.CLOSED
        updated_trade.exit_price = 155.0
        updated_trade.pnl = 50.0  # (155 - 150) * 10
        updated_trade.closed_at = datetime.utcnow()

        with patch('services.trade_service.TradeService.exit_trade') as mock_exit:
            mock_exit.return_value = {
                "success": True,
                "trade": updated_trade,
                "status_code": 200
            }

            response = client.post(
                f"/trades/exit/{TEST_TRADE.id}",
                json=exit_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            assert response.json()["status"] == "CLOSED"
            assert response.json()["exit_price"] == 155.0
            assert response.json()["pnl"] == 50.0

    @pytest.mark.asyncio
    async def test_exit_trade_not_found(self):
        """Test exiting non-existent trade."""
        exit_data = {"exit_price": 155.0}

        with patch('services.trade_service.TradeService.exit_trade') as mock_exit:
            mock_exit.return_value = {
                "success": False,
                "message": "Trade not found",
                "status_code": 404
            }

            response = client.post(
                "/trades/exit/nonexistent_id",
                json=exit_data,
                headers=get_auth_headers()
            )

            assert response.status_code == 404
            assert "Trade not found" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_exit_all_trades_success(self):
        """Test successful exit of all trades."""
        with patch('services.trade_service.TradeService.exit_all_trades') as mock_exit_all:
            mock_exit_all.return_value = {
                "success": True,
                "message": "Exited 2 trades successfully, 0 failed",
                "trades_exited": 2,
                "trades_failed": 0,
                "total_pnl": 100.0,
                "status_code": 200
            }

            response = client.post(
                "/trades/exit-all",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert data["trades_exited"] == 2
            assert data["trades_failed"] == 0
            assert data["total_pnl"] == 100.0

    @pytest.mark.asyncio
    async def test_exit_all_trades_no_active_trades(self):
        """Test exit all when no active trades exist."""
        with patch('services.trade_service.TradeService.exit_all_trades') as mock_exit_all:
            mock_exit_all.return_value = {
                "success": True,
                "message": "No active trades to exit",
                "trades_exited": 0,
                "trades_failed": 0,
                "total_pnl": 0,
                "status_code": 200
            }

            response = client.post(
                "/trades/exit-all",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            assert response.json()["trades_exited"] == 0

    @pytest.mark.asyncio
    async def test_get_performance_success(self):
        """Test successful performance metrics retrieval."""
        performance_data = {
            "total_pnl": 250.0,
            "margin_utilization_percent": 15.0,
            "available_margin": 8500.0,
            "active_trades_count": 1,
            "total_trades_count": 5,
            "winning_trades": 3,
            "losing_trades": 1
        }

        with patch('services.trade_service.TradeService.get_performance') as mock_performance:
            mock_performance.return_value = {
                "success": True,
                "performance": performance_data,
                "status_code": 200
            }

            response = client.get(
                "/trades/performance",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert data["total_pnl"] == 250.0
            assert data["margin_utilization_percent"] == 15.0
            assert data["active_trades_count"] == 1

    @pytest.mark.asyncio
    async def test_get_trades_success(self):
        """Test successful trades retrieval."""
        trades_list = [TEST_TRADE]

        with patch('services.trade_service.TradeService.get_user_trades') as mock_get_trades:
            mock_get_trades.return_value = {
                "success": True,
                "trades": trades_list,
                "count": 1,
                "status_code": 200
            }

            response = client.get(
                "/trades/",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["symbol"] == "AAPL"

    @pytest.mark.asyncio
    async def test_get_trades_with_status_filter(self):
        """Test trades retrieval with status filter."""
        active_trades = [TEST_TRADE]

        with patch('services.trade_service.TradeService.get_user_trades') as mock_get_trades:
            mock_get_trades.return_value = {
                "success": True,
                "trades": active_trades,
                "count": 1,
                "status_code": 200
            }

            response = client.get(
                "/trades/?status_filter=ACTIVE",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["status"] == "ACTIVE"

    @pytest.mark.asyncio
    async def test_get_watcher_status_success(self):
        """Test successful watcher status retrieval."""
        watcher_status = {
            "enabled": True,
            "running": True,
            "update_interval_seconds": 5,
            "monitored_trades_count": 2,
            "last_check": "2023-01-01T12:00:00"
        }

        with patch('services.trade_watcher.get_watcher_status') as mock_status:
            mock_status.return_value = watcher_status

            response = client.get(
                "/trades/watcher/status",
                headers=get_auth_headers()
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"]["enabled"] is True
            assert data["status"]["running"] is True
            assert data["status"]["monitored_trades_count"] == 2

    @pytest.mark.asyncio
    async def test_trade_builder_validation(self):
        """Test TradeBuilder validation scenarios."""
        # Test missing required fields
        invalid_trades = [
            {
                "trade_type": "BUY",
                "quantity": 10,
                "entry_price": 150.0
                # Missing symbol
            },
            {
                "symbol": "AAPL",
                "quantity": 10,
                "entry_price": 150.0
                # Missing trade_type
            },
            {
                "symbol": "AAPL",
                "trade_type": "BUY",
                "entry_price": 150.0
                # Missing quantity
            },
            {
                "symbol": "AAPL",
                "trade_type": "BUY",
                "quantity": 10
                # Missing entry_price
            }
        ]

        for invalid_trade in invalid_trades:
            response = client.post(
                "/trades/create",
                json=invalid_trade,
                headers=get_auth_headers()
            )
            assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_stop_loss_target_price_validation(self):
        """Test stop loss and target price validation logic."""
        # Invalid stop loss for BUY trade (stop loss >= entry price)
        invalid_buy_trade = {
            "symbol": "AAPL",
            "trade_type": "BUY",
            "quantity": 10,
            "entry_price": 150.0,
            "stop_loss": 155.0  # Invalid: stop loss should be < entry price for BUY
        }

        response = client.post(
            "/trades/create",
            json=invalid_buy_trade,
            headers=get_auth_headers()
        )
        assert response.status_code == 400

        # Invalid target price for BUY trade (target price <= entry price)
        invalid_buy_target = {
            "symbol": "AAPL",
            "trade_type": "BUY",
            "quantity": 10,
            "entry_price": 150.0,
            "target_price": 145.0  # Invalid: target should be > entry price for BUY
        }

        response = client.post(
            "/trades/create",
            json=invalid_buy_target,
            headers=get_auth_headers()
        )
        assert response.status_code == 400

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
