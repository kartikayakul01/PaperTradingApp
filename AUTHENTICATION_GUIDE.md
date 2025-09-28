# Authentication System Guide

## Overview

The Paper Trading application now requires authentication for all data access and operations. This comprehensive authentication system uses JWT tokens to secure both REST API endpoints and WebSocket connections.

## Authentication Flow

### 1. User Registration
```http
POST /auth/register
Content-Type: application/json

{
  "client_id": "unique_client_id",
  "name": "User Name",
  "email": "user@example.com",
  "phone": "+1234567890",
  "password": "SecurePassword123!",
  "initial_amount": 10000.0
}
```

### 2. User Login
```http
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

**Response:**
```json
{
  "message": "Login successful",
  "user": {
    "client_id": "unique_client_id",
    "email": "user@example.com",
    "name": "User Name"
  },
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Headers:**
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

## Protected Endpoints

### Market Data Endpoints (All require authentication)

#### Get Live Price
```http
GET /market/live/{symbol}
Authorization: Bearer <jwt_token>
```

#### Get All Prices
```http
GET /market/prices
Authorization: Bearer <jwt_token>
```

#### Get Subscriptions
```http
GET /market/subscriptions
Authorization: Bearer <jwt_token>
```

#### Subscribe to Symbol
```http
POST /market/subscribe/{symbol}
Authorization: Bearer <jwt_token>
```

#### Unsubscribe from Symbol
```http
DELETE /market/subscriptions/{symbol}
Authorization: Bearer <jwt_token>
```

#### Get Market Status
```http
GET /market/status
Authorization: Bearer <jwt_token>
```

### Portfolio Endpoints (All require authentication)

#### Get User Portfolio
```http
GET /portfolio/
Authorization: Bearer <jwt_token>
```

#### Update Portfolio Margin
```http
PUT /portfolio/margin
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "available_margin": 15000.0,
  "utilized_margin": 5000.0
}
```

#### Update Portfolio P&L
```http
PUT /portfolio/pnl
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
  "total_pnl": 1500.0
}
```

#### Get Portfolio Summary
```http
GET /portfolio/summary
Authorization: Bearer <jwt_token>
```

## WebSocket Authentication

### Connection Flow

1. **Connect to WebSocket**
   ```javascript
   const socket = io('http://localhost:5000');
   ```

2. **Authenticate with JWT Token**
   ```javascript
   socket.emit('authenticate', {
     token: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'
   });
   ```

3. **Listen for Authentication Response**
   ```javascript
   socket.on('authenticated', (data) => {
     console.log('Authenticated:', data);
     // Now you can use other WebSocket events
   });
   
   socket.on('authentication_failed', (data) => {
     console.error('Authentication failed:', data);
   });
   ```

### WebSocket Events (All require authentication)

#### Subscribe to Symbol
```javascript
socket.emit('subscribe_symbol', {
  symbol: 'AAPL'
});
```

#### Unsubscribe from Symbol
```javascript
socket.emit('unsubscribe_symbol', {
  symbol: 'AAPL'
});
```

#### Receive Price Updates
```javascript
socket.on('price_update', (data) => {
  console.log('Price update:', data);
  // { symbol: 'AAPL', price: 150.25, timestamp: '2023-...' }
});
```

## Error Responses

### 401 Unauthorized
```json
{
  "detail": "Invalid or expired token"
}
```

### 403 Forbidden
```json
{
  "detail": "Insufficient permissions. Required role: admin"
}
```

### WebSocket Authentication Error
```json
{
  "message": "Authentication required. Please authenticate first.",
  "event": "subscribe_symbol"
}
```

## Implementation Details

### JWT Token Structure
- **Algorithm:** HS256
- **Expiration:** 24 hours
- **Payload:**
  ```json
  {
    "client_id": "user_id",
    "email": "user@example.com",
    "role": "user",
    "exp": 1640995200,
    "iat": 1640908800
  }
  ```

### Security Features

1. **Token Validation:** All endpoints validate JWT tokens
2. **User Logging:** All authenticated actions are logged with user information
3. **WebSocket Security:** WebSocket connections require authentication before use
4. **Role-based Access:** Support for different user roles (user, admin)
5. **Token Expiration:** Automatic token expiration after 24 hours

### Middleware Components

- **`middleware/auth_middleware.py`:** FastAPI authentication dependencies
- **`core/socket.py`:** WebSocket authentication handlers
- **`utils/security.py`:** JWT token creation and verification

## Testing

Run the authentication test suite:

```bash
python testing/test_authentication.py
```

This will test:
- User registration and login
- Protected endpoint access without authentication (should fail)
- Protected endpoint access with authentication (should succeed)
- Invalid token rejection

## Client Implementation Examples

### JavaScript/Node.js
```javascript
// Login and get token
const loginResponse = await fetch('http://localhost:8000/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ email: 'user@example.com', password: 'password' })
});

const { token } = await loginResponse.json();

// Use token for API calls
const pricesResponse = await fetch('http://localhost:8000/market/prices', {
  headers: { 'Authorization': `Bearer ${token}` }
});

// WebSocket authentication
const socket = io('http://localhost:5000');
socket.emit('authenticate', { token });
```

### Python
```python
import requests

# Login
login_response = requests.post('http://localhost:8000/auth/login', json={
    'email': 'user@example.com',
    'password': 'password'
})
token = login_response.json()['token']

# Use token
headers = {'Authorization': f'Bearer {token}'}
prices_response = requests.get('http://localhost:8000/market/prices', headers=headers)
```

## Security Best Practices

1. **Store tokens securely** (e.g., httpOnly cookies, secure storage)
2. **Use HTTPS in production**
3. **Implement token refresh mechanism**
4. **Set appropriate CORS policies**
5. **Monitor authentication logs**
6. **Use strong JWT secrets in production**

## Environment Variables

```bash
JWT_SECRET_KEY=your-super-secret-key-change-in-production
```

## Troubleshooting

### Common Issues

1. **401 Unauthorized:** Check if token is included in Authorization header
2. **Token expired:** Login again to get a new token
3. **WebSocket authentication failed:** Ensure you authenticate after connecting
4. **Invalid token format:** Token should be in format `Bearer <token>`

### Debug Logging

Enable debug logging to see authentication details:
```python
logging.basicConfig(level=logging.DEBUG)
```
