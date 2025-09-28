"""
Simple test script to verify the registration endpoint works.
"""
import requests
import json

def test_registration():
    """Test the user registration endpoint"""
    url = "http://localhost:5000/auth/register"
    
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
        print("❌ Could not connect to the server. Make sure the FastAPI app is running on port 5000.")
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")

def test_login():
    """Test the user login endpoint and verify JWT token in response headers"""
    url = "http://localhost:5000/auth/login"
    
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
        print("❌ Could not connect to the server. Make sure the FastAPI app is running on port 5000.")
    except Exception as e:
        print(f"❌ Test failed with error: {str(e)}")

def run_all_tests():
    """Run all authentication tests"""
    print("=" * 60)
    print("RUNNING AUTHENTICATION TESTS")
    print("=" * 60)
    
    # Run registration test
    test_registration()
    
    # Run login test
    test_login()
    
    print("\n" + "=" * 60)
    print("TESTS COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    run_all_tests()
