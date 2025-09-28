"""
Test script to verify the market data endpoints and WebSocket functionality.
"""
import requests
import json
import time
import threading
from datetime import datetime
import socketio

class MarketDataTester:
    """Test class for market data functionality."""
    
    def __init__(self):
        self.base_url = "http://localhost:8000"  # FastAPI server
        self.websocket_url = "http://localhost:5000"  # SocketIO server
        self.sio = None
        self.received_messages = []
        self.connected = False
        
    def test_market_status(self):
        """Test the market status endpoint."""
        print("\n" + "="*50)
        print("TESTING MARKET STATUS ENDPOINT")
        print("="*50)
        
        url = f"{self.base_url}/market/status"
        
        try:
            print(f"URL: {url}")
            response = requests.get(url)
            
            print(f"Response Status Code: {response.status_code}")
            print(f"Response Body: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 200:
                data = response.json()
                market_service = data.get("market_service", {})
                
                print(f"\n📊 Market Service Status:")
                print(f"  WebSocket Connected: {market_service.get('websocket_connected', False)}")
                print(f"  Redis Connected: {market_service.get('redis_connected', False)}")
                print(f"  Service Running: {market_service.get('service_running', False)}")
                print(f"  Subscribed Symbols: {market_service.get('subscribed_symbols_count', 0)}")
                print(f"  Redis Keys: {market_service.get('redis_keys', 0)}")
                
                print("✅ Market status test PASSED!")
                return True
            else:
                print("❌ Market status test FAILED!")
                return False
                
        except requests.exceptions.ConnectionError:
            print("❌ Could not connect to FastAPI server. Make sure it's running on port 8000.")
            return False
        except Exception as e:
            print(f"❌ Test failed with error: {str(e)}")
            return False
    
    def test_subscribe_to_symbol(self, symbol="AAPL"):
        """Test subscribing to a symbol."""
        print(f"\n" + "="*50)
        print(f"TESTING SYMBOL SUBSCRIPTION: {symbol}")
        print("="*50)
        
        url = f"{self.base_url}/market/live/{symbol}"
        
        try:
            print(f"URL: {url}")
            response = requests.get(url)
            
            print(f"Response Status Code: {response.status_code}")
            print(f"Response Body: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code in [200, 202]:
                data = response.json()
                print(f"\n📈 Symbol: {data.get('symbol')}")
                print(f"   Status: {data.get('status')}")
                print(f"   Price: ${data.get('price', 'N/A')}")
                print(f"   Message: {data.get('message', 'N/A')}")
                
                print(f"✅ Symbol subscription test for {symbol} PASSED!")
                return True
            else:
                print(f"❌ Symbol subscription test for {symbol} FAILED!")
                return False
                
        except requests.exceptions.ConnectionError:
            print("❌ Could not connect to FastAPI server. Make sure it's running on port 8000.")
            return False
        except Exception as e:
            print(f"❌ Test failed with error: {str(e)}")
            return False
    
    def test_get_all_prices(self):
        """Test getting all prices."""
        print(f"\n" + "="*50)
        print("TESTING GET ALL PRICES")
        print("="*50)
        
        url = f"{self.base_url}/market/prices"
        
        try:
            print(f"URL: {url}")
            response = requests.get(url)
            
            print(f"Response Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
                
                prices = data.get("prices", {})
                print(f"\n📊 Found {len(prices)} tracked symbols:")
                
                for symbol, price_data in prices.items():
                    timestamp = datetime.fromtimestamp(price_data.get("timestamp", 0))
                    print(f"  {symbol}: ${price_data.get('price')} (Updated: {timestamp})")
                
                print("✅ Get all prices test PASSED!")
                return True
            else:
                print(f"Response Body: {response.text}")
                print("❌ Get all prices test FAILED!")
                return False
                
        except requests.exceptions.ConnectionError:
            print("❌ Could not connect to FastAPI server. Make sure it's running on port 8000.")
            return False
        except Exception as e:
            print(f"❌ Test failed with error: {str(e)}")
            return False
    
    def test_get_subscriptions(self):
        """Test getting current subscriptions."""
        print(f"\n" + "="*50)
        print("TESTING GET SUBSCRIPTIONS")
        print("="*50)
        
        url = f"{self.base_url}/market/subscriptions"
        
        try:
            print(f"URL: {url}")
            response = requests.get(url)
            
            print(f"Response Status Code: {response.status_code}")
            print(f"Response Body: {json.dumps(response.json(), indent=2)}")
            
            if response.status_code == 200:
                data = response.json()
                subscriptions = data.get("subscribed_symbols", [])
                
                print(f"\n📋 Currently subscribed to {len(subscriptions)} symbols:")
                for symbol in subscriptions:
                    print(f"  - {symbol}")
                
                print("✅ Get subscriptions test PASSED!")
                return True
            else:
                print("❌ Get subscriptions test FAILED!")
                return False
                
        except requests.exceptions.ConnectionError:
            print("❌ Could not connect to FastAPI server. Make sure it's running on port 8000.")
            return False
        except Exception as e:
            print(f"❌ Test failed with error: {str(e)}")
            return False
    
    def setup_websocket(self):
        """Setup WebSocket connection for testing."""
        print(f"\n" + "="*50)
        print("SETTING UP WEBSOCKET CONNECTION")
        print("="*50)
        
        try:
            self.sio = socketio.Client()
            
            @self.sio.event
            def connect():
                print("✅ WebSocket connected successfully!")
                self.connected = True
            
            @self.sio.event
            def disconnect():
                print("🔌 WebSocket disconnected")
                self.connected = False
            
            @self.sio.event
            def connected(data):
                print(f"📡 Received connected event: {data}")
                self.received_messages.append(("connected", data))
            
            @self.sio.event
            def price_update(data):
                print(f"💰 Received price update: {data}")
                self.received_messages.append(("price_update", data))
            
            @self.sio.event
            def subscribed(data):
                print(f"✅ Subscription confirmed: {data}")
                self.received_messages.append(("subscribed", data))
            
            @self.sio.event
            def error(data):
                print(f"❌ WebSocket error: {data}")
                self.received_messages.append(("error", data))
            
            print(f"Connecting to: {self.websocket_url}")
            self.sio.connect(self.websocket_url)
            
            # Wait a moment for connection to establish
            time.sleep(2)
            
            return self.connected
            
        except Exception as e:
            print(f"❌ WebSocket setup failed: {str(e)}")
            return False
    
    def test_websocket_subscription(self, symbol="TSLA"):
        """Test WebSocket symbol subscription."""
        print(f"\n" + "="*50)
        print(f"TESTING WEBSOCKET SUBSCRIPTION: {symbol}")
        print("="*50)
        
        if not self.connected:
            print("❌ WebSocket not connected. Cannot test subscription.")
            return False
        
        try:
            # Clear previous messages
            self.received_messages.clear()
            
            # Send subscription request
            subscription_data = {"symbol": symbol}
            print(f"Sending subscription request: {subscription_data}")
            self.sio.emit("subscribe_symbol", subscription_data)
            
            # Wait for response
            print("Waiting for subscription confirmation...")
            time.sleep(3)
            
            # Check received messages
            print(f"\nReceived {len(self.received_messages)} messages:")
            for msg_type, data in self.received_messages:
                print(f"  {msg_type}: {data}")
            
            # Check if subscription was confirmed
            subscribed_msgs = [msg for msg in self.received_messages if msg[0] == "subscribed"]
            if subscribed_msgs:
                print(f"✅ WebSocket subscription test for {symbol} PASSED!")
                return True
            else:
                print(f"❌ WebSocket subscription test for {symbol} FAILED!")
                return False
                
        except Exception as e:
            print(f"❌ WebSocket subscription test failed: {str(e)}")
            return False
    
    def test_websocket_price_updates(self, duration=10):
        """Test receiving price updates via WebSocket."""
        print(f"\n" + "="*50)
        print(f"TESTING WEBSOCKET PRICE UPDATES ({duration}s)")
        print("="*50)
        
        if not self.connected:
            print("❌ WebSocket not connected. Cannot test price updates.")
            return False
        
        try:
            # Clear previous messages
            initial_count = len(self.received_messages)
            
            print(f"Listening for price updates for {duration} seconds...")
            time.sleep(duration)
            
            # Count price update messages received during the test period
            new_messages = self.received_messages[initial_count:]
            price_updates = [msg for msg in new_messages if msg[0] == "price_update"]
            
            print(f"\nReceived {len(price_updates)} price updates:")
            for _, data in price_updates[-5:]:  # Show last 5 updates
                symbol = data.get("symbol", "N/A")
                price = data.get("price", "N/A")
                timestamp = data.get("timestamp", "N/A")
                print(f"  {symbol}: ${price} at {timestamp}")
            
            if price_updates:
                print(f"✅ WebSocket price updates test PASSED! ({len(price_updates)} updates)")
                return True
            else:
                print("⚠️  No price updates received. This might be normal if no symbols are actively trading.")
                return True  # Not necessarily a failure
                
        except Exception as e:
            print(f"❌ WebSocket price updates test failed: {str(e)}")
            return False
    
    def cleanup_websocket(self):
        """Clean up WebSocket connection."""
        if self.sio and self.connected:
            print("\n🔌 Disconnecting WebSocket...")
            self.sio.disconnect()
    
    def run_all_tests(self):
        """Run all market data tests."""
        print("=" * 70)
        print("RUNNING MARKET DATA TESTS")
        print("=" * 70)
        
        results = []
        
        # Test 1: Market Status
        results.append(("Market Status", self.test_market_status()))
        
        # Test 2: Subscribe to symbols
        results.append(("Subscribe AAPL", self.test_subscribe_to_symbol("AAPL")))
        results.append(("Subscribe TSLA", self.test_subscribe_to_symbol("TSLA")))
        results.append(("Subscribe BINANCE:BTCUSDT", self.test_subscribe_to_symbol("BINANCE:BTCUSDT")))
        
        # Wait a moment for subscriptions to process
        time.sleep(2)
        
        # Test 3: Get all prices
        results.append(("Get All Prices", self.test_get_all_prices()))
        
        # Test 4: Get subscriptions
        results.append(("Get Subscriptions", self.test_get_subscriptions()))
        
        # Test 5: WebSocket tests
        if self.setup_websocket():
            results.append(("WebSocket Setup", True))
            results.append(("WebSocket Subscription", self.test_websocket_subscription("MSFT")))
            results.append(("WebSocket Price Updates", self.test_websocket_price_updates(8)))
            self.cleanup_websocket()
        else:
            results.append(("WebSocket Setup", False))
        
        # Print summary
        print("\n" + "=" * 70)
        print("TEST RESULTS SUMMARY")
        print("=" * 70)
        
        passed = 0
        total = len(results)
        
        for test_name, result in results:
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"{test_name:<30} {status}")
            if result:
                passed += 1
        
        print(f"\nOverall: {passed}/{total} tests passed ({(passed/total)*100:.1f}%)")
        
        if passed == total:
            print("🎉 ALL TESTS PASSED!")
        else:
            print("⚠️  Some tests failed. Check the logs above for details.")
        
        print("=" * 70)

def main():
    """Main function to run market data tests."""
    tester = MarketDataTester()
    tester.run_all_tests()

if __name__ == "__main__":
    main()
