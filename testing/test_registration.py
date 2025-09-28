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

if __name__ == "__main__":
    test_registration()
