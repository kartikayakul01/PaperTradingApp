# Paper Trading Backend

A FastAPI/Flask hybrid backend for a paper trading application with user authentication, portfolio management, and **real-time market data**.

## 🚀 Features

- **User Authentication** - JWT-based registration and login
- **Real-time Market Data** - Live stock prices via Finnhub WebSocket API
- **WebSocket Support** - Real-time price updates to connected clients
- **Redis Integration** - Efficient price storage with configurable limits
- **RESTful API** - Comprehensive endpoints for all functionality
- **Layered Architecture** - Clean separation of concerns
- **Comprehensive Testing** - Full test suite for all components

## 🏗️ Architecture

### Dual Server Setup
- **FastAPI Server** (Port 8000) - REST API endpoints
- **Flask-SocketIO Server** (Port 5000) - WebSocket connections

### Data Flow
1. **Finnhub WebSocket** → **Market Service** → **Redis Storage**
2. **Redis** → **Polling Service** → **SocketIO Broadcast**
3. **Client Requests** → **FastAPI Controllers** → **Services** → **Database/Redis**

## 📋 Prerequisites

- Python 3.8+
- MongoDB (for user data)
- Redis (for market data)
- Finnhub API Token (free at [finnhub.io](https://finnhub.io))

## 🛠️ Installation

1. **Clone and navigate to the project:**
   ```bash
   cd "e:\react project\PaperTrading"
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Setup environment variables:**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` with your configuration:
   ```env
   # Database Configuration
   MONGO_URI=mongodb://localhost:27017
   DATABASE_NAME=paper_trading
   
   # Security Configuration
   JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production
   
   # Market Data Configuration
   FINNHUB_TOKEN=your-finnhub-api-token-here
   REDIS_URL=redis://localhost:6379/0
   REDIS_SIZE=10000
   UPDATE_INTERVAL=1
   ```

4. **Start required services:**
   ```bash
   # Start MongoDB (if not running)
   mongod
   
   # Start Redis (if not running)  
   redis-server
   ```

5. **Run the application:**
   ```bash
   python main.py
   ```

## 🌐 API Endpoints

### Authentication
- `POST /auth/register` - User registration
- `POST /auth/login` - User login (returns JWT token)

### Market Data
- `GET /market/live/{symbol}` - Get/subscribe to live price
- `GET /market/prices` - Get all tracked prices
- `GET /market/subscriptions` - Get subscribed symbols
- `POST /market/subscribe/{symbol}` - Manual subscription
- `DELETE /market/subscriptions/{symbol}` - Unsubscribe
- `GET /market/status` - Service status

### WebSocket Events
- **Client → Server**: `subscribe_symbol`, `unsubscribe_symbol`
- **Server → Client**: `price_update`, `connected`, `subscribed`, `unsubscribed`

## 🔌 WebSocket Usage

Connect to WebSocket at `ws://localhost:5000/socket.io/`

```javascript
const socket = io('http://localhost:5000');

// Listen for price updates
socket.on('price_update', (data) => {
    console.log(`${data.symbol}: $${data.price} at ${data.timestamp}`);
});

// Subscribe to a symbol
socket.emit('subscribe_symbol', { symbol: 'AAPL' });
```

## 🧪 Testing

### Run Authentication Tests Only
```bash
python testing/test_registration.py
```

### Run All Tests (Including Market Data)
```bash
python testing/test_registration.py --comprehensive
```

### Run Market Data Tests Only
```bash
python testing/test_market_data.py
```

## 📊 Usage Examples

### 1. Subscribe to Stock Price
```bash
curl "http://localhost:8000/market/live/AAPL"
```

### 2. Get All Tracked Prices
```bash
curl "http://localhost:8000/market/prices"
```

### 3. Check Service Status
```bash
curl "http://localhost:8000/market/status"
```

### 4. Subscribe to Crypto
```bash
curl "http://localhost:8000/market/live/BINANCE:BTCUSDT"
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FINNHUB_TOKEN` | Finnhub API token | Required |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `REDIS_SIZE` | Max keys in Redis | `10000` |
| `UPDATE_INTERVAL` | Polling interval (seconds) | `5` |
| `MONGO_URI` | MongoDB connection | `mongodb://localhost:27017` |
| `JWT_SECRET_KEY` | JWT signing key | Required |

### Supported Symbols

The system supports various symbol formats:
- **US Stocks**: `AAPL`, `TSLA`, `MSFT`
- **Crypto**: `BINANCE:BTCUSDT`, `COINBASE:BTC-USD`
- **Forex**: `OANDA:EUR_USD`

## 🏃‍♂️ Quick Start

1. **Get Finnhub Token**: Sign up at [finnhub.io](https://finnhub.io)
2. **Start Services**: `mongod` and `redis-server`
3. **Configure**: Update `.env` with your Finnhub token
4. **Run**: `python main.py`
5. **Test**: Visit `http://localhost:8000` for API docs
6. **WebSocket**: Connect to `ws://localhost:5000/socket.io/`

## 📁 Project Structure

```
PaperTrading/
├── controllers/          # API endpoints
│   ├── auth_controller.py
│   └── market_controller.py
├── core/                # Core configuration
│   ├── config.py
│   ├── database.py
│   ├── redis_client.py
│   └── socket.py
├── models/              # Data models
│   ├── user.py
│   ├── portfolio.py
│   └── market.py
├── services/            # Business logic
│   ├── auth_service.py
│   └── market_service.py
├── testing/             # Test suite
│   ├── test_registration.py
│   └── test_market_data.py
├── utils/               # Utilities
│   ├── security.py
│   └── helpers.py
└── main.py             # Application entry point
```

## 🚨 Troubleshooting

### Common Issues

1. **WebSocket Connection Failed**
   - Ensure Flask-SocketIO server is running on port 5000
   - Check firewall settings

2. **No Price Updates**
   - Verify Finnhub token is valid
   - Check if symbols are actively trading
   - Ensure Redis is running

3. **Redis Connection Error**
   - Start Redis server: `redis-server`
   - Check Redis URL in `.env`

4. **MongoDB Connection Error**
   - Start MongoDB: `mongod`
   - Verify MongoDB URI in `.env`

### Logs

The application provides comprehensive logging. Check console output for:
- WebSocket connection status
- Market data subscriptions
- Redis operations
- Error messages

## 🤝 Contributing

1. Follow the existing layered architecture
2. Add tests for new functionality
3. Update documentation
4. Ensure proper error handling

## 📄 License

This project is for educational purposes.
