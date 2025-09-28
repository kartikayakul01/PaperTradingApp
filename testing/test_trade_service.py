"""
Unit tests for trade service and TradeBuilder.
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from bson import ObjectId
from datetime import datetime

from services.trade_service import TradeService, TradeBuilder
from models.trade import TradeType, TradeStatus, TradeCreateRequest, TradeInDB
from models.portfolio import PortfolioInDB

class TestTradeBuilder:
    """Test class for TradeBuilder pattern."""

    def test_builder_fluent_interface(self):
        """Test TradeBuilder fluent interface."""
        builder = TradeBuilder()
        
        # Test fluent chaining
        result = (builder
                 .set_symbol("AAPL")
                 .set_type(TradeType.BUY)
                 .set_quantity(10)
                 .set_entry_price(150.0)
                 .set_portfolio_id("507f1f77bcf86cd799439011")
                 .set_margin_used(1500.0))
        
        assert result is builder  # Should return self for chaining

    def test_builder_valid_trade_creation(self):
        """Test creating a valid trade with TradeBuilder."""
        builder = TradeBuilder()
        
        trade = (builder
                .set_symbol("AAPL")
                .set_type(TradeType.BUY)
                .set_quantity(10)
                .set_entry_price(150.0)
                .set_stop_loss(140.0)
                .set_target_price(160.0)
                .set_portfolio_id("507f1f77bcf86cd799439011")
                .set_margin_used(1500.0)
                .build())
        
        assert isinstance(trade, TradeInDB)
        assert trade.symbol == "AAPL"
        assert trade.trade_type == TradeType.BUY
        assert trade.quantity == 10
        assert trade.entry_price == 150.0
        assert trade.stop_loss == 140.0
        assert trade.target_price == 160.0
        assert trade.status == TradeStatus.ACTIVE
        assert trade.pnl == 0.0

    def test_builder_missing_required_fields(self):
        """Test TradeBuilder validation for missing required fields."""
        builder = TradeBuilder()
        
        # Test missing symbol
        with pytest.raises(ValueError, match="Symbol is required"):
            builder.set_type(TradeType.BUY).set_quantity(10).set_entry_price(150.0).build()
        
        # Test missing trade type
        builder = TradeBuilder()
        with pytest.raises(ValueError, match="Trade type is required"):
            builder.set_symbol("AAPL").set_quantity(10).set_entry_price(150.0).build()
        
        # Test missing quantity
        builder = TradeBuilder()
        with pytest.raises(ValueError, match="Quantity must be positive"):
            builder.set_symbol("AAPL").set_type(TradeType.BUY).set_entry_price(150.0).build()
        
        # Test missing entry price
        builder = TradeBuilder()
        with pytest.raises(ValueError, match="Entry price must be positive"):
            builder.set_symbol("AAPL").set_type(TradeType.BUY).set_quantity(10).build()

    def test_builder_invalid_values(self):
        """Test TradeBuilder validation for invalid values."""
        builder = TradeBuilder()
        
        # Test negative quantity
        with pytest.raises(ValueError, match="Quantity must be positive"):
            (builder
             .set_symbol("AAPL")
             .set_type(TradeType.BUY)
             .set_quantity(-5)
             .set_entry_price(150.0)
             .set_portfolio_id("507f1f77bcf86cd799439011")
             .set_margin_used(1500.0)
             .build())
        
        # Test zero entry price
        builder = TradeBuilder()
        with pytest.raises(ValueError, match="Entry price must be positive"):
            (builder
             .set_symbol("AAPL")
             .set_type(TradeType.BUY)
             .set_quantity(10)
             .set_entry_price(0)
             .set_portfolio_id("507f1f77bcf86cd799439011")
             .set_margin_used(1500.0)
             .build())

    def test_builder_stop_loss_validation(self):
        """Test stop loss validation logic."""
        builder = TradeBuilder()
        
        # Invalid stop loss for BUY trade (>= entry price)
        with pytest.raises(ValueError, match="Stop loss for BUY trade must be less than entry price"):
            (builder
             .set_symbol("AAPL")
             .set_type(TradeType.BUY)
             .set_quantity(10)
             .set_entry_price(150.0)
             .set_stop_loss(155.0)
             .set_portfolio_id("507f1f77bcf86cd799439011")
             .set_margin_used(1500.0)
             .build())
        
        # Invalid stop loss for SELL trade (<= entry price)
        builder = TradeBuilder()
        with pytest.raises(ValueError, match="Stop loss for SELL trade must be greater than entry price"):
            (builder
             .set_symbol("AAPL")
             .set_type(TradeType.SELL)
             .set_quantity(10)
             .set_entry_price(150.0)
             .set_stop_loss(145.0)
             .set_portfolio_id("507f1f77bcf86cd799439011")
             .set_margin_used(1500.0)
             .build())

    def test_builder_target_price_validation(self):
        """Test target price validation logic."""
        builder = TradeBuilder()
        
        # Invalid target price for BUY trade (<= entry price)
        with pytest.raises(ValueError, match="Target price for BUY trade must be greater than entry price"):
            (builder
             .set_symbol("AAPL")
             .set_type(TradeType.BUY)
             .set_quantity(10)
             .set_entry_price(150.0)
             .set_target_price(145.0)
             .set_portfolio_id("507f1f77bcf86cd799439011")
             .set_margin_used(1500.0)
             .build())
        
        # Invalid target price for SELL trade (>= entry price)
        builder = TradeBuilder()
        with pytest.raises(ValueError, match="Target price for SELL trade must be less than entry price"):
            (builder
             .set_symbol("AAPL")
             .set_type(TradeType.SELL)
             .set_quantity(10)
             .set_entry_price(150.0)
             .set_target_price(155.0)
             .set_portfolio_id("507f1f77bcf86cd799439011")
             .set_margin_used(1500.0)
             .build())

    def test_builder_symbol_normalization(self):
        """Test symbol normalization (uppercase, trimmed)."""
        builder = TradeBuilder()
        
        trade = (builder
                .set_symbol("  aapl  ")  # lowercase with spaces
                .set_type(TradeType.BUY)
                .set_quantity(10)
                .set_entry_price(150.0)
                .set_portfolio_id("507f1f77bcf86cd799439011")
                .set_margin_used(1500.0)
                .build())
        
        assert trade.symbol == "AAPL"

class TestTradeService:
    """Test class for TradeService."""

    def setup_method(self):
        """Set up test fixtures."""
        self.trade_service = TradeService()
        self.test_user_id = "test_user_123"
        self.test_portfolio = PortfolioInDB(
            id="507f1f77bcf86cd799439011",
            user_id=self.test_user_id,
            available_margin=10000.0,
            utilized_margin=0.0,
            total_pnl=0.0
        )

    @pytest.mark.asyncio
    async def test_create_trade_success(self):
        """Test successful trade creation."""
        trade_request = TradeCreateRequest(
            symbol="AAPL",
            trade_type=TradeType.BUY,
            quantity=10,
            entry_price=150.0,
            stop_loss=140.0,
            target_price=160.0
        )

        with patch.object(self.trade_service.portfolio_repo, 'get_portfolio_by_user_id') as mock_get_portfolio, \
             patch.object(self.trade_service.trade_repo, 'create_trade') as mock_create_trade, \
             patch.object(self.trade_service.portfolio_repo, 'update_portfolio') as mock_update_portfolio:
            
            mock_get_portfolio.return_value = self.test_portfolio
            mock_create_trade.return_value = ObjectId("507f1f77bcf86cd799439012")
            mock_update_portfolio.return_value = True

            result = await self.trade_service.create_trade(self.test_user_id, trade_request)

            assert result["success"] is True
            assert result["status_code"] == 201
            assert result["trade"].symbol == "AAPL"
            assert result["trade"].quantity == 10
            
            # Verify portfolio update was called with correct margin calculations
            mock_update_portfolio.assert_called_once()
            update_args = mock_update_portfolio.call_args[1]
            assert update_args["available_margin"] == 8500.0  # 10000 - 1500
            assert update_args["utilized_margin"] == 1500.0

    @pytest.mark.asyncio
    async def test_create_trade_insufficient_margin(self):
        """Test trade creation with insufficient margin."""
        trade_request = TradeCreateRequest(
            symbol="AAPL",
            trade_type=TradeType.BUY,
            quantity=100,  # Requires 15000 margin
            entry_price=150.0
        )

        with patch.object(self.trade_service.portfolio_repo, 'get_portfolio_by_user_id') as mock_get_portfolio:
            mock_get_portfolio.return_value = self.test_portfolio

            result = await self.trade_service.create_trade(self.test_user_id, trade_request)

            assert result["success"] is False
            assert result["status_code"] == 400
            assert "Insufficient margin" in result["message"]

    @pytest.mark.asyncio
    async def test_create_trade_portfolio_not_found(self):
        """Test trade creation when portfolio doesn't exist."""
        trade_request = TradeCreateRequest(
            symbol="AAPL",
            trade_type=TradeType.BUY,
            quantity=10,
            entry_price=150.0
        )

        with patch.object(self.trade_service.portfolio_repo, 'get_portfolio_by_user_id') as mock_get_portfolio:
            mock_get_portfolio.return_value = None

            result = await self.trade_service.create_trade(self.test_user_id, trade_request)

            assert result["success"] is False
            assert result["status_code"] == 404
            assert "Portfolio not found" in result["message"]

    @pytest.mark.asyncio
    async def test_exit_trade_success_with_market_price(self):
        """Test successful trade exit using market price from Redis."""
        test_trade = TradeInDB(
            id="507f1f77bcf86cd799439012",
            portfolio_id="507f1f77bcf86cd799439011",
            symbol="AAPL",
            trade_type=TradeType.BUY,
            quantity=10,
            entry_price=150.0,
            margin_used=1500.0,
            status=TradeStatus.ACTIVE,
            created_at=datetime.utcnow(),
            pnl=0.0
        )

        with patch.object(self.trade_service.trade_repo, 'get_trade_by_id') as mock_get_trade, \
             patch.object(self.trade_service.redis_client, 'get_price') as mock_get_price, \
             patch.object(self.trade_service.trade_repo, 'close_trade') as mock_close_trade, \
             patch.object(self.trade_service.portfolio_repo, 'get_portfolio_by_user_id') as mock_get_portfolio, \
             patch.object(self.trade_service.portfolio_repo, 'update_portfolio') as mock_update_portfolio, \
             patch.object(self.trade_service.trade_repo, 'get_trade_by_id') as mock_get_updated_trade:

            mock_get_trade.return_value = test_trade
            mock_get_price.return_value = {"c": 155.0}  # Current price
            mock_close_trade.return_value = True
            mock_get_portfolio.return_value = self.test_portfolio
            mock_update_portfolio.return_value = True
            
            # Return updated trade
            updated_trade = test_trade.model_copy()
            updated_trade.status = TradeStatus.CLOSED
            updated_trade.exit_price = 155.0
            updated_trade.pnl = 50.0
            mock_get_updated_trade.return_value = updated_trade

            result = await self.trade_service.exit_trade("507f1f77bcf86cd799439012")

            assert result["success"] is True
            assert result["status_code"] == 200
            assert result["trade"].pnl == 50.0
            assert result["trade"].exit_price == 155.0

    @pytest.mark.asyncio
    async def test_exit_trade_with_manual_price(self):
        """Test trade exit with manually specified price."""
        test_trade = TradeInDB(
            id="507f1f77bcf86cd799439012",
            portfolio_id="507f1f77bcf86cd799439011",
            symbol="AAPL",
            trade_type=TradeType.BUY,
            quantity=10,
            entry_price=150.0,
            margin_used=1500.0,
            status=TradeStatus.ACTIVE,
            created_at=datetime.utcnow(),
            pnl=0.0
        )

        with patch.object(self.trade_service.trade_repo, 'get_trade_by_id') as mock_get_trade, \
             patch.object(self.trade_service.trade_repo, 'close_trade') as mock_close_trade, \
             patch.object(self.trade_service.portfolio_repo, 'get_portfolio_by_user_id') as mock_get_portfolio, \
             patch.object(self.trade_service.portfolio_repo, 'update_portfolio') as mock_update_portfolio:

            mock_get_trade.return_value = test_trade
            mock_close_trade.return_value = True
            mock_get_portfolio.return_value = self.test_portfolio
            mock_update_portfolio.return_value = True

            # Return updated trade
            updated_trade = test_trade.model_copy()
            updated_trade.status = TradeStatus.CLOSED
            updated_trade.exit_price = 160.0
            updated_trade.pnl = 100.0
            mock_get_trade.return_value = updated_trade

            result = await self.trade_service.exit_trade("507f1f77bcf86cd799439012", 160.0)

            assert result["success"] is True
            assert result["trade"].exit_price == 160.0

    @pytest.mark.asyncio
    async def test_exit_trade_not_found(self):
        """Test exiting non-existent trade."""
        with patch.object(self.trade_service.trade_repo, 'get_trade_by_id') as mock_get_trade:
            mock_get_trade.return_value = None

            result = await self.trade_service.exit_trade("nonexistent_id")

            assert result["success"] is False
            assert result["status_code"] == 404
            assert "Trade not found" in result["message"]

    @pytest.mark.asyncio
    async def test_exit_trade_already_closed(self):
        """Test exiting already closed trade."""
        closed_trade = TradeInDB(
            id="507f1f77bcf86cd799439012",
            portfolio_id="507f1f77bcf86cd799439011",
            symbol="AAPL",
            trade_type=TradeType.BUY,
            quantity=10,
            entry_price=150.0,
            margin_used=1500.0,
            status=TradeStatus.CLOSED,
            created_at=datetime.utcnow(),
            pnl=50.0
        )

        with patch.object(self.trade_service.trade_repo, 'get_trade_by_id') as mock_get_trade:
            mock_get_trade.return_value = closed_trade

            result = await self.trade_service.exit_trade("507f1f77bcf86cd799439012")

            assert result["success"] is False
            assert result["status_code"] == 400
            assert "Trade is already closed" in result["message"]

    def test_calculate_pnl_buy_trade(self):
        """Test PnL calculation for BUY trades."""
        buy_trade = TradeInDB(
            id="test_id",
            portfolio_id="portfolio_id",
            symbol="AAPL",
            trade_type=TradeType.BUY,
            quantity=10,
            entry_price=150.0,
            margin_used=1500.0,
            status=TradeStatus.ACTIVE,
            created_at=datetime.utcnow(),
            pnl=0.0
        )

        # Profit scenario
        pnl_profit = self.trade_service._calculate_pnl(buy_trade, 160.0)
        assert pnl_profit == 100.0  # (160 - 150) * 10

        # Loss scenario
        pnl_loss = self.trade_service._calculate_pnl(buy_trade, 140.0)
        assert pnl_loss == -100.0  # (140 - 150) * 10

    def test_calculate_pnl_sell_trade(self):
        """Test PnL calculation for SELL trades."""
        sell_trade = TradeInDB(
            id="test_id",
            portfolio_id="portfolio_id",
            symbol="AAPL",
            trade_type=TradeType.SELL,
            quantity=10,
            entry_price=150.0,
            margin_used=1500.0,
            status=TradeStatus.ACTIVE,
            created_at=datetime.utcnow(),
            pnl=0.0
        )

        # Profit scenario (price goes down)
        pnl_profit = self.trade_service._calculate_pnl(sell_trade, 140.0)
        assert pnl_profit == 100.0  # (150 - 140) * 10

        # Loss scenario (price goes up)
        pnl_loss = self.trade_service._calculate_pnl(sell_trade, 160.0)
        assert pnl_loss == -100.0  # (150 - 160) * 10

    @pytest.mark.asyncio
    async def test_get_performance_success(self):
        """Test successful performance metrics retrieval."""
        stats = {
            "active_trades": 2,
            "total_trades": 10,
            "winning_trades": 6,
            "losing_trades": 3
        }

        with patch.object(self.trade_service.portfolio_repo, 'get_portfolio_by_user_id') as mock_get_portfolio, \
             patch.object(self.trade_service.trade_repo, 'get_trade_statistics') as mock_get_stats:
            
            mock_get_portfolio.return_value = self.test_portfolio
            mock_get_stats.return_value = stats

            result = await self.trade_service.get_performance(self.test_user_id)

            assert result["success"] is True
            assert result["performance"].total_pnl == 0.0
            assert result["performance"].available_margin == 10000.0
            assert result["performance"].active_trades_count == 2
            assert result["performance"].total_trades_count == 10

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
