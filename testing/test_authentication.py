"""
Test authentication system for all endpoints.
"""
import asyncio
import requests
import json
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API Configuration
BASE_URL = "http://localhost:8000"
WEBSOCKET_URL = "ws://localhost:5000"

class AuthenticationTester:
    """Test class for authentication system."""
    
    def __init__(self):
        self.jwt_token = None
        self.user_data = None
        
    def test_user_registration(self):
        """Test user registration."""
        logger.info("Testing user registration...")
        
        registration_data = {
            "client_id": f"test_auth_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "name": "Auth Test User",
            "email": f"auth_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}@example.com",
            "phone": "+1234567890",
            "password": "SecurePassword123!",
            "initial_amount": 10000.0
        }
        
        try:
            response = requests.post(f"{BASE_URL}/auth/register", json=registration_data)
            
            if response.status_code == 200:
                logger.info("✅ User registration successful")
                self.user_data = registration_data
                return True
            else:
                logger.error(f"❌ Registration failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Registration error: {e}")
            return False
    
    def test_user_login(self):
        """Test user login and JWT token retrieval."""
        logger.info("Testing user login...")
        
        if not self.user_data:
            logger.error("❌ No user data available for login test")
            return False
        
        login_data = {
            "email": self.user_data["email"],
            "password": self.user_data["password"]
        }
        
        try:
            response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
            
            if response.status_code == 200:
                response_data = response.json()
                self.jwt_token = response_data.get("token")
                
                # Check if token is also in Authorization header
                auth_header = response.headers.get("Authorization")
                
                if self.jwt_token and auth_header:
                    logger.info("✅ Login successful - JWT token received in both body and header")
                    logger.info(f"Token: {self.jwt_token[:20]}...")
                    return True
                else:
                    logger.error("❌ Login failed - JWT token missing")
                    return False
            else:
                logger.error(f"❌ Login failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Login error: {e}")
            return False
    
    def test_protected_endpoints_without_auth(self):
        """Test that protected endpoints reject requests without authentication."""
        logger.info("Testing protected endpoints without authentication...")
        
        protected_endpoints = [
            ("GET", "/market/prices"),
            ("GET", "/market/subscriptions"),
            ("GET", "/market/status"),
            ("GET", "/market/live/AAPL"),
            ("POST", "/market/subscribe/AAPL"),
            ("DELETE", "/market/subscriptions/AAPL"),
            ("GET", "/portfolio/"),
            ("GET", "/portfolio/summary"),
        ]
        
        success_count = 0
        
        for method, endpoint in protected_endpoints:
            try:
                if method == "GET":
                    response = requests.get(f"{BASE_URL}{endpoint}")
                elif method == "POST":
                    response = requests.post(f"{BASE_URL}{endpoint}")
                elif method == "DELETE":
                    response = requests.delete(f"{BASE_URL}{endpoint}")
                
                if response.status_code == 401:
                    logger.info(f"✅ {method} {endpoint} correctly rejected (401)")
                    success_count += 1
                else:
                    logger.error(f"❌ {method} {endpoint} should return 401, got {response.status_code}")
                    
            except Exception as e:
                logger.error(f"❌ Error testing {method} {endpoint}: {e}")
        
        logger.info(f"Protected endpoints test: {success_count}/{len(protected_endpoints)} passed")
        return success_count == len(protected_endpoints)
    
    def test_protected_endpoints_with_auth(self):
        """Test that protected endpoints work with valid authentication."""
        logger.info("Testing protected endpoints with authentication...")
        
        if not self.jwt_token:
            logger.error("❌ No JWT token available for authenticated tests")
            return False
        
        headers = {"Authorization": f"Bearer {self.jwt_token}"}
        
        protected_endpoints = [
            ("GET", "/market/prices"),
            ("GET", "/market/subscriptions"),
            ("GET", "/market/status"),
            ("GET", "/market/live/AAPL"),
            ("GET", "/portfolio/"),
            ("GET", "/portfolio/summary"),
        ]
        
        success_count = 0
        
        for method, endpoint in protected_endpoints:
            try:
                if method == "GET":
                    response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
                
                if response.status_code in [200, 202, 404]:  # 404 is acceptable for portfolio if not found
                    logger.info(f"✅ {method} {endpoint} accessible with auth ({response.status_code})")
                    success_count += 1
                else:
                    logger.error(f"❌ {method} {endpoint} failed with auth: {response.status_code} - {response.text}")
                    
            except Exception as e:
                logger.error(f"❌ Error testing {method} {endpoint} with auth: {e}")
        
        logger.info(f"Authenticated endpoints test: {success_count}/{len(protected_endpoints)} passed")
        return success_count == len(protected_endpoints)
    
    def test_invalid_token(self):
        """Test that invalid tokens are rejected."""
        logger.info("Testing invalid token rejection...")
        
        invalid_tokens = [
            "invalid.token.here",
            "Bearer invalid.token.here",
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid.signature",
            ""
        ]
        
        success_count = 0
        
        for token in invalid_tokens:
            headers = {"Authorization": f"Bearer {token}"}
            
            try:
                response = requests.get(f"{BASE_URL}/market/prices", headers=headers)
                
                if response.status_code == 401:
                    logger.info(f"✅ Invalid token correctly rejected: '{token[:20]}...'")
                    success_count += 1
                else:
                    logger.error(f"❌ Invalid token accepted: '{token[:20]}...' (got {response.status_code})")
                    
            except Exception as e:
                logger.error(f"❌ Error testing invalid token: {e}")
        
        logger.info(f"Invalid token test: {success_count}/{len(invalid_tokens)} passed")
        return success_count == len(invalid_tokens)
    
    def run_all_tests(self):
        """Run all authentication tests."""
        logger.info("🚀 Starting Authentication System Tests")
        logger.info("=" * 60)
        
        tests = [
            ("User Registration", self.test_user_registration),
            ("User Login", self.test_user_login),
            ("Protected Endpoints Without Auth", self.test_protected_endpoints_without_auth),
            ("Protected Endpoints With Auth", self.test_protected_endpoints_with_auth),
            ("Invalid Token Rejection", self.test_invalid_token),
        ]
        
        passed_tests = 0
        total_tests = len(tests)
        
        for test_name, test_func in tests:
            logger.info(f"\n📋 Running: {test_name}")
            logger.info("-" * 40)
            
            try:
                if test_func():
                    passed_tests += 1
                    logger.info(f"✅ {test_name} PASSED")
                else:
                    logger.error(f"❌ {test_name} FAILED")
            except Exception as e:
                logger.error(f"❌ {test_name} ERROR: {e}")
        
        logger.info("\n" + "=" * 60)
        logger.info(f"🏁 Authentication Tests Complete: {passed_tests}/{total_tests} passed")
        
        if passed_tests == total_tests:
            logger.info("🎉 All authentication tests passed!")
            return True
        else:
            logger.error(f"⚠️  {total_tests - passed_tests} test(s) failed")
            return False

def main():
    """Main function to run authentication tests."""
    print("🔐 Paper Trading Authentication System Tests")
    print("=" * 60)
    print("Make sure the FastAPI server is running on http://localhost:8000")
    print("=" * 60)
    
    tester = AuthenticationTester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎯 All tests passed! Authentication system is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Please check the logs above.")
    
    return success

if __name__ == "__main__":
    main()
