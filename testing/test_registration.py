"""
Simple test script to verify the registration endpoint works.
"""
import requests
import json
import time

def test_registration():
    """Test the user registration endpoint"""
    url = "http://localhost:8000/auth/register"
    
    # Test data
    test_user = {
        "client_id": "TEST001",
        "name": "John Doe",
        "email": "john.doe@example.com",
        "phone": "1234567890",
        "password": "securepassword123",
        "initial_amount": 10000.0
    }
    
    try:
        print("Testing user registration...")
        print(f"URL: {url}")
        print(f"Data: {json.dumps(test_user, indent=2)}")
        
        response = requests.post(url, json=test_user)
        
        print(f"\nResponse Status Code: {response.status_code}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 200:
            print("✅ Registration test PASSED!")
        else:
            print("❌ Registration test FAILED!")
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to the server. Make sure the FastAPI app is running on port 8000.")
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")

def test_login():
    """Test the user login endpoint and verify JWT token in response headers"""
    url = "http://localhost:8000/auth/login"
    
    # Test data - use the same user from registration test
    test_login_data = {
        "email": "john.doe@example.com",
        "password": "securepassword123"
    }
    
    try:
        print("\nTesting user login...")
        print(f"URL: {url}")
        print(f"Data: {json.dumps(test_login_data, indent=2)}")
        
        response = requests.post(url, json=test_login_data)
        
        print(f"\nResponse Status Code: {response.status_code}")
        print(f"Response Body: {response.text}")
        
        # Check response headers for JWT token
        print(f"\nResponse Headers:")
        for header, value in response.headers.items():
            print(f"  {header}: {value}")
        
        if response.status_code == 200:
            # Parse response JSON
            response_data = response.json()
            
            # Check if token exists in response body
            if "token" in response_data:
                print(f"\n✅ JWT Token found in response body: {response_data['token'][:50]}...")
            else:
                print("\n❌ JWT Token NOT found in response body")
            
            # Check if Authorization header exists
            auth_header = response.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                print(f"✅ JWT Token found in Authorization header: {auth_header[:50]}...")
                print("✅ Login test PASSED!")
            else:
                print("❌ JWT Token NOT found in Authorization header")
                print("❌ Login test FAILED!")
        else:
            print("❌ Login test FAILED!")
            
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to the server. Make sure the FastAPI app is running on port 8000.")
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")

def run_all_tests():
    """Run all authentication tests"""
    print("=" * 60)
    print("RUNNING AUTHENTICATION TESTS")
    print("=" * 60)
    
    # Clean up any existing test data
    try:
        import subprocess
        import sys
        result = subprocess.run([sys.executable, "testing/cleanup_test_data.py"], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("🧹 Test data cleanup completed")
        else:
            print("⚠️  Test data cleanup had issues (continuing anyway)")
    except Exception as e:
        print(f"⚠️  Could not run cleanup: {e}")
    
    # Run registration test
    test_registration()
    
    # Wait a moment between tests to avoid race conditions
    time.sleep(1)
    
    # Run login test
    test_login()
    
    print("\n" + "=" * 60)
    print("AUTHENTICATION TESTS COMPLETED")
    print("=" * 60)

def run_comprehensive_tests():
    """Run all tests including market data tests"""
    print("=" * 80)
    print("RUNNING COMPREHENSIVE PAPER TRADING TESTS")
    print("=" * 80)
    
    # Run authentication tests first
    run_all_tests()
    
    # Import and run market data tests
    try:
        from test_market_data import MarketDataTester
        print("\n" + "=" * 80)
        print("STARTING MARKET DATA TESTS")
        print("=" * 80)
        
        market_tester = MarketDataTester()
        market_tester.run_all_tests()
        
    except ImportError as e:
        print(f"\n❌ Could not import market data tests: {e}")
        print("Make sure test_market_data.py is in the same directory.")
    except Exception as e:
        print(f"\n❌ Market data tests failed: {e}")
    
    print("\n" + "=" * 80)
    print("ALL TESTS COMPLETED")
    print("=" * 80)

if __name__ == "__main__":
    # Check if user wants to run comprehensive tests
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--comprehensive":
        run_comprehensive_tests()
    else:
        run_all_tests()
