"""
Comprehensive test suite for MarketDataService.
"""
import unittest
import time
import threading
import json
import sys
import os
from unittest.mock import Mock, patch, MagicMock, call
from datetime import datetime
import logging

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import the service to test
from services.market_service import MarketDataService

class TestMarketDataService(unittest.TestCase):
    """Test cases for MarketDataService."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.service = MarketDataService()
        
    def tearDown(self):
        """Clean up after each test method."""
        if self.service.is_running:
            self.service.stop()
        time.sleep(0.1)  # Allow cleanup
    
    def test_init(self):
        """Test service initialization."""
        logger.info("Testing service initialization...")
        
        self.assertIsNone(self.service.ws)
        self.assertEqual(len(self.service.subscribed_symbols), 0)
        self.assertFalse(self.service.is_connected)
        self.assertFalse(self.service.is_running)
        self.assertIsNone(self.service.polling_thread)
        self.assertIsNone(self.service.websocket_thread)
        
        logger.info("✅ Service initialization test passed")
    
    @patch('services.market_service.settings')
    @patch('services.market_service.redis_client')
    def test_start_without_token(self, mock_redis, mock_settings):
        """Test starting service without Finnhub token."""
        logger.info("Testing service start without token...")
        
        mock_settings.FINNHUB_TOKEN = None
        
        self.service.start()
        
        self.assertFalse(self.service.is_running)
        mock_redis.connect.assert_not_called()
        
        logger.info("✅ Start without token test passed")
    
    @patch('services.market_service.settings')
    @patch('services.market_service.redis_client')
    def test_start_redis_connection_failed(self, mock_redis, mock_settings):
        """Test starting service when Redis connection fails."""
        logger.info("Testing service start with Redis connection failure...")
        
        mock_settings.FINNHUB_TOKEN = "test_token"
        mock_redis.connect.return_value = False
        
        self.service.start()
        
        self.assertFalse(self.service.is_running)
        mock_redis.connect.assert_called_once()
        
        logger.info("✅ Redis connection failure test passed")
    
    @patch('services.market_service.settings')
    @patch('services.market_service.redis_client')
    @patch('services.market_service.threading.Thread')
    def test_start_success(self, mock_thread, mock_redis, mock_settings):
        """Test successful service start."""
        logger.info("Testing successful service start...")
        
        mock_settings.FINNHUB_TOKEN = "test_token"
        mock_redis.connect.return_value = True
        mock_thread_instance = Mock()
        mock_thread.return_value = mock_thread_instance
        
        self.service.start()
        
        self.assertTrue(self.service.is_running)
        mock_redis.connect.assert_called_once()
        
        # Check that threads were created and started
        self.assertEqual(mock_thread.call_count, 2)  # websocket and polling threads
        self.assertEqual(mock_thread_instance.start.call_count, 2)
        
        logger.info("✅ Successful service start test passed")
    
    def test_start_already_running(self):
        """Test starting service when already running."""
        logger.info("Testing start when already running...")
        
        self.service.is_running = True
        
        with patch('services.market_service.logger') as mock_logger:
            self.service.start()
            mock_logger.warning.assert_called_with("Market data service is already running")
        
        logger.info("✅ Already running test passed")
    
    @patch('services.market_service.redis_client')
    def test_stop(self, mock_redis):
        """Test stopping the service."""
        logger.info("Testing service stop...")
        
        # Set up running state
        self.service.is_running = True
        mock_ws = Mock()
        self.service.ws = mock_ws
        
        self.service.stop()
        
        self.assertFalse(self.service.is_running)
        mock_ws.close.assert_called_once()
        mock_redis.disconnect.assert_called_once()
        
        logger.info("✅ Service stop test passed")
    
    def test_subscribe_symbol_not_connected(self):
        """Test subscribing to symbol when not connected."""
        logger.info("Testing subscribe when not connected...")
        
        self.service.is_connected = False
        
        result = self.service.subscribe_symbol("AAPL")
        
        self.assertFalse(result)
        self.assertNotIn("AAPL", self.service.subscribed_symbols)
        
        logger.info("✅ Subscribe when not connected test passed")
    
    def test_subscribe_symbol_already_subscribed(self):
        """Test subscribing to already subscribed symbol."""
        logger.info("Testing subscribe to already subscribed symbol...")
        
        self.service.is_connected = True
        self.service.subscribed_symbols.add("AAPL")
        
        result = self.service.subscribe_symbol("AAPL")
        
        self.assertTrue(result)
        
        logger.info("✅ Already subscribed test passed")
    
    def test_subscribe_symbol_success(self):
        """Test successful symbol subscription."""
        logger.info("Testing successful symbol subscription...")
        
        self.service.is_connected = True
        mock_ws = Mock()
        self.service.ws = mock_ws
        
        result = self.service.subscribe_symbol("AAPL")
        
        self.assertTrue(result)
        self.assertIn("AAPL", self.service.subscribed_symbols)
        
        # Check that subscription message was sent
        expected_msg = json.dumps({"type": "subscribe", "symbol": "AAPL"})
        mock_ws.send.assert_called_once_with(expected_msg)
        
        logger.info("✅ Successful subscription test passed")
    
    def test_subscribe_symbol_websocket_error(self):
        """Test subscription with WebSocket error."""
        logger.info("Testing subscription with WebSocket error...")
        
        self.service.is_connected = True
        mock_ws = Mock()
        mock_ws.send.side_effect = Exception("WebSocket error")
        self.service.ws = mock_ws
        
        result = self.service.subscribe_symbol("AAPL")
        
        self.assertFalse(result)
        self.assertNotIn("AAPL", self.service.subscribed_symbols)
        
        logger.info("✅ Subscription WebSocket error test passed")
    
    def test_unsubscribe_symbol_not_connected(self):
        """Test unsubscribing when not connected."""
        logger.info("Testing unsubscribe when not connected...")
        
        self.service.is_connected = False
        
        result = self.service.unsubscribe_symbol("AAPL")
        
        self.assertTrue(result)  # Should return True even if not connected
        
        logger.info("✅ Unsubscribe when not connected test passed")
    
    def test_unsubscribe_symbol_not_subscribed(self):
        """Test unsubscribing from non-subscribed symbol."""
        logger.info("Testing unsubscribe from non-subscribed symbol...")
        
        self.service.is_connected = True
        
        result = self.service.unsubscribe_symbol("AAPL")
        
        self.assertTrue(result)  # Should return True even if not subscribed
        
        logger.info("✅ Unsubscribe non-subscribed test passed")
    
    def test_unsubscribe_symbol_success(self):
        """Test successful symbol unsubscription."""
        logger.info("Testing successful symbol unsubscription...")
        
        self.service.is_connected = True
        self.service.subscribed_symbols.add("AAPL")
        mock_ws = Mock()
        self.service.ws = mock_ws
        
        result = self.service.unsubscribe_symbol("AAPL")
        
        self.assertTrue(result)
        self.assertNotIn("AAPL", self.service.subscribed_symbols)
        
        # Check that unsubscription message was sent
        expected_msg = json.dumps({"type": "unsubscribe", "symbol": "AAPL"})
        mock_ws.send.assert_called_once_with(expected_msg)
        
        logger.info("✅ Successful unsubscription test passed")
    
    def test_unsubscribe_symbol_websocket_error(self):
        """Test unsubscription with WebSocket error."""
        logger.info("Testing unsubscription with WebSocket error...")
        
        self.service.is_connected = True
        self.service.subscribed_symbols.add("AAPL")
        mock_ws = Mock()
        mock_ws.send.side_effect = Exception("WebSocket error")
        self.service.ws = mock_ws
        
        result = self.service.unsubscribe_symbol("AAPL")
        
        self.assertFalse(result)
        self.assertIn("AAPL", self.service.subscribed_symbols)  # Should still be subscribed
        
        logger.info("✅ Unsubscription WebSocket error test passed")
    
    @patch('services.market_service.redis_client')
    def test_get_current_price(self, mock_redis):
        """Test getting current price."""
        logger.info("Testing get current price...")
        
        expected_price = {"price": 150.25, "timestamp": 1640995200}
        mock_redis.get_price.return_value = expected_price
        
        result = self.service.get_current_price("AAPL")
        
        self.assertEqual(result, expected_price)
        mock_redis.get_price.assert_called_once_with("AAPL")
        
        logger.info("✅ Get current price test passed")
    
    @patch('services.market_service.redis_client')
    def test_get_all_prices(self, mock_redis):
        """Test getting all prices."""
        logger.info("Testing get all prices...")
        
        expected_prices = {
            "AAPL": {"price": 150.25, "timestamp": 1640995200},
            "TSLA": {"price": 250.50, "timestamp": 1640995200}
        }
        mock_redis.get_all_prices.return_value = expected_prices
        
        result = self.service.get_all_prices()
        
        self.assertEqual(result, expected_prices)
        mock_redis.get_all_prices.assert_called_once()
        
        logger.info("✅ Get all prices test passed")
    
    def test_get_subscribed_symbols(self):
        """Test getting subscribed symbols."""
        logger.info("Testing get subscribed symbols...")
        
        self.service.subscribed_symbols.add("AAPL")
        self.service.subscribed_symbols.add("TSLA")
        
        result = self.service.get_subscribed_symbols()
        
        self.assertEqual(result, {"AAPL", "TSLA"})
        self.assertIsNot(result, self.service.subscribed_symbols)  # Should be a copy
        
        logger.info("✅ Get subscribed symbols test passed")
    
    def test_is_websocket_connected(self):
        """Test WebSocket connection status."""
        logger.info("Testing WebSocket connection status...")
        
        self.service.is_connected = False
        self.assertFalse(self.service.is_websocket_connected())
        
        self.service.is_connected = True
        self.assertTrue(self.service.is_websocket_connected())
        
        logger.info("✅ WebSocket connection status test passed")
    
    @patch('services.market_service.websocket.WebSocketApp')
    @patch('services.market_service.settings')
    def test_start_websocket(self, mock_settings, mock_websocket_app):
        """Test WebSocket initialization."""
        logger.info("Testing WebSocket initialization...")
        
        mock_settings.FINNHUB_TOKEN = "test_token"
        mock_ws_instance = Mock()
        mock_websocket_app.return_value = mock_ws_instance
        
        # Run in a separate thread to avoid blocking
        thread = threading.Thread(target=self.service._start_websocket, daemon=True)
        thread.start()
        time.sleep(0.1)  # Allow initialization
        
        # Check that WebSocket was created with correct URL
        expected_url = "wss://ws.finnhub.io?token=test_token"
        mock_websocket_app.assert_called_once()
        args, kwargs = mock_websocket_app.call_args
        self.assertEqual(args[0], expected_url)
        
        # Check that callbacks are provided
        self.assertIn('on_open', kwargs)
        self.assertIn('on_message', kwargs)
        self.assertIn('on_error', kwargs)
        self.assertIn('on_close', kwargs)
        
        logger.info("✅ WebSocket initialization test passed")
    
    @patch('services.market_service.redis_client')
    @patch('services.market_service.broadcast_price_update')
    def test_websocket_on_message_trade_data(self, mock_broadcast, mock_redis):
        """Test WebSocket message handling for trade data."""
        logger.info("Testing WebSocket trade data handling...")
        
        # Create a mock WebSocket message
        trade_message = {
            "type": "trade",
            "data": [
                {
                    "s": "AAPL",
                    "p": 150.25,
                    "t": 1640995200000  # timestamp in milliseconds
                }
            ]
        }
        
        # Mock the WebSocket app and get the on_message callback
        with patch('services.market_service.websocket.WebSocketApp') as mock_ws_app:
            mock_ws_instance = Mock()
            mock_ws_app.return_value = mock_ws_instance
            
            # Start WebSocket to get callbacks
            thread = threading.Thread(target=self.service._start_websocket, daemon=True)
            thread.start()
            time.sleep(0.1)
            
            # Get the on_message callback
            _, kwargs = mock_ws_app.call_args
            on_message = kwargs['on_message']
            
            # Call the on_message callback with test data
            on_message(mock_ws_instance, json.dumps(trade_message))
            
            # Verify Redis was called to store price
            mock_redis.set_price.assert_called_once_with("AAPL", 150.25)
            
            # Verify broadcast was called
            mock_broadcast.assert_called_once()
            
        logger.info("✅ WebSocket trade data handling test passed")
    
    @patch('services.market_service.redis_client')
    @patch('services.market_service.broadcast_price_update')
    @patch('services.market_service.settings')
    def test_start_polling(self, mock_settings, mock_broadcast, mock_redis):
        """Test polling thread functionality."""
        logger.info("Testing polling thread...")
        
        mock_settings.UPDATE_INTERVAL = 0.1  # Fast polling for test
        
        # Mock Redis data
        mock_prices = {
            "AAPL": {"price": 150.25, "timestamp": 1640995200},
            "TSLA": {"price": 250.50, "timestamp": 1640995200}
        }
        mock_redis.get_all_prices.return_value = mock_prices
        
        # Start polling in a separate thread
        self.service.is_running = True
        polling_thread = threading.Thread(target=self.service._start_polling, daemon=True)
        polling_thread.start()
        
        # Let it run for a short time
        time.sleep(0.3)
        self.service.is_running = False
        
        # Verify that Redis was called
        self.assertTrue(mock_redis.get_all_prices.called)
        
        # Verify that broadcast was called for each symbol
        self.assertTrue(mock_broadcast.called)
        
        logger.info("✅ Polling thread test passed")

class TestMarketServiceIntegration(unittest.TestCase):
    """Integration tests for MarketDataService."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.service = MarketDataService()
    
    def tearDown(self):
        """Clean up after integration tests."""
        if self.service.is_running:
            self.service.stop()
        time.sleep(0.1)
    
    def test_service_lifecycle(self):
        """Test complete service lifecycle."""
        logger.info("Testing service lifecycle...")
        
        # Test initial state
        self.assertFalse(self.service.is_running)
        self.assertFalse(self.service.is_connected)
        self.assertEqual(len(self.service.subscribed_symbols), 0)
        
        # Test subscription management without connection
        result = self.service.subscribe_symbol("AAPL")
        self.assertFalse(result)
        
        # Test getting prices (should work with Redis mock)
        with patch('services.market_service.redis_client') as mock_redis:
            mock_redis.get_price.return_value = {"price": 150.25, "timestamp": 1640995200}
            price = self.service.get_current_price("AAPL")
            self.assertEqual(price["price"], 150.25)
        
        logger.info("✅ Service lifecycle test passed")

def run_all_tests():
    """Run all market service tests."""
    logger.info("🚀 Starting Market Service Tests")
    logger.info("=" * 70)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestMarketDataService))
    suite.addTests(loader.loadTestsFromTestCase(TestMarketServiceIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    logger.info("=" * 70)
    logger.info(f"🏁 Market Service Tests Complete")
    logger.info(f"Tests run: {result.testsRun}")
    logger.info(f"Failures: {len(result.failures)}")
    logger.info(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        logger.info("🎉 All market service tests passed!")
        return True
    else:
        logger.error("⚠️  Some market service tests failed")
        if result.failures:
            logger.error("Failures:")
            for test, traceback in result.failures:
                logger.error(f"  - {test}: {traceback}")
        if result.errors:
            logger.error("Errors:")
            for test, traceback in result.errors:
                logger.error(f"  - {test}: {traceback}")
        return False

if __name__ == "__main__":
    run_all_tests()
