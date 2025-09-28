# Paper Trading Backend

A FastAPI/Flask hybrid backend for a paper trading application with user authentication, portfolio management, trading, and **real-time market data**.



## 🚀 Features

- **User Authentication** - JWT-based login, all endpoints protected
- **Portfolio Management** - Margin, P&L, and summaries
- **Trading System** - Create/exit trades, bulk exit, performance metrics
- **Real-time Market Data** - Live prices via Finnhub WebSocket API
- **WebSocket Support** - Real-time broadcasts to clients with auth
- **Redis Integration** - Efficient price storage with size limits
- **RESTful API** - Auth, Market, Portfolio, Trades endpoints
- **Error Handling** - Consistent status codes and error bodies
- **Input Validation** - Pydantic models and custom checks
- **Rate Limiting (optional)** - Redis-backed throttling recommendations
- **Layered Architecture** - Controllers, services, repositories
- **Comprehensive Testing** - Unit/integration tests and runners

## 🏗️ Architecture
## Layered Architecture is Used
### Dual Server Setup
- **FastAPI Server** (Port 8000) - REST API endpoints
- **Flask-SocketIO Server** (Port 5000) - WebSocket connections

### Data Flow
1. **Finnhub WebSocket** → **Market Service** → **Redis Storage**
2. **Redis** → **Polling Service** → **SocketIO Broadcast**
3. **Client Requests** → **FastAPI Controllers** → **Services** → **Database/Redis**

### LLD Class Diagram

If you want the diagram to render in the README, place the image under `docs/images/tradimg.png` and update the path below. For now, it references your local file path.

![LLD Class Diagram](https://uml.planttext.com/plantuml/png/TLNBRkCm3BmRy3y8lUoflx3eDfjZi4MzHSzQcKc8A991qMs3elzUFxAMH2j7SsZEK9gn7m9hulvirHzt-VXBkaLtQ2w1uLnNuOIkqwJFgjFcf0_GyCM28Z2itS52sc7ykVCE7Azwwih2dXLxHNWuicfn1D6x4ReELdSxtu8DT-gphfGoLeUWNWBGL8wb9q-yznQzg8_2GTIUlOMjwuSzlZAcP-XyGFQ4iEPRm4k1j0HEp2cGapL0RsW4qQ-UZrT032fN7tkqBP2elcesnxIwqtG2_grPBsDoCHllcBorG6iz4HCq9M0vaH8uoqYHNCKEszR2koPOYOXGVesb-jW_s0sD7hsq9V8hfeqN7EFP_DCXdGujXet5OL8iDjuC6oJFm3p48iZvBup2iWsOdf3_s-37CDzE-i8Hk-7zt6Bg_lvdwlA2qQOMwNhXkQadJK2H9-v-YoPsb0WYMbU9WPSTqWn8F1vBwlAeEtrtrL6CNvgBE6VnVHgG0hnAogpoUkqh1Pb9vksYlQUEBD4tyDJ48bctDX0TCWg56Du-CHdBgRFmoPZrHnfnWRa60SudA8frzG2k7NunTVKD)


## 🧩 Design Patterns Used

- **Observer**
  - Market data produced in `services/market_service.py` is broadcast to WebSocket clients via `core/socket.py`. Clients subscribe/unsubscribe to symbols, decoupling producers from consumers and enabling real-time updates.

- **Builder (TradeBuilder)**
  - Trade construction and business-rule validation are encapsulated in `services/trade_service.py` using a fluent builder-like approach before persistence and margin checks.

- **Repository**
  - Data access is isolated via `repositories/` (`user_repository.py`, `portfolio_repository.py`, `trade_repository.py`), keeping controllers/services storage-agnostic and testable.

- **Dependency Injection (FastAPI Depends)**
  - Auth/user context is injected with `fastapi.Depends`, e.g., `get_current_user` and `require_role` in `middleware/auth_middleware.py`, resulting in thin controllers.

- **Singleton (module-level instances)**
  - Shared clients/services exposed once, e.g., `core/redis_client.py`'s `redis_client` and `services/market_service.py`'s `market_service`, centralizing resource management.

- **Middleware (cross-cutting concerns)**
  - Authentication/authorization centralized in `middleware/auth_middleware.py`, applied consistently to REST and WebSocket flows.

## 🗄️ Database Design

Current implementation uses MongoDB (document store) for users/portfolios/trades and Redis for market prices. Below is a relational schema design you can use if migrating to a relational database (e.g., PostgreSQL/MySQL). Indexing guidance applies to either RDBMS or MongoDB (via appropriate indexes).

### Relational Schema (Proposed)

- `users`
  - id (PK, UUID)
  - client_id (unique)
  - name
  - email (unique, indexed)
  - phone (unique, indexed)
  - password_hash
  - role (user|admin)
  - created_at, updated_at

- `portfolios`
  - id (PK, UUID)
  - user_id (FK → users.id, indexed)
  - available_margin (numeric)
  - utilized_margin (numeric)
  - total_pnl (numeric)
  - version (int for optimistic locking)
  - created_at, updated_at

- `trades`
  - id (PK, UUID)
  - user_id (FK → users.id, indexed)
  - symbol (indexed)
  - quantity (numeric)
  - trade_type (BUY|SELL)
  - entry_price (numeric)
  - stop_loss (numeric, nullable)
  - target_price (numeric, nullable)
  - status (ACTIVE|CLOSED) (indexed)
  - exit_price (numeric, nullable)
  - pnl (numeric, nullable)
  - created_at, updated_at, closed_at (nullable)

- `trade_events` (optional audit)
  - id (PK)
  - trade_id (FK → trades.id, indexed)
  - event_type (CREATED|EXITED|SL_HIT|TP_HIT)
  - data (jsonb/text)
  - created_at

### Indexing (Performance)

- `users(email)`, `users(phone)`, `users(client_id)` unique indexes
- `portfolios(user_id)`
- `trades(user_id, status)` composite for common queries
- `trades(symbol, status)` for active symbol searches
- Time-based indexes (e.g., `trades(created_at)`) for reporting

For MongoDB, create equivalent indexes on collections for `email`, `client_id`, `user_id`, `status`, `symbol`, and timestamps.

### Concurrency & Consistency

- Use transactions for multi-record updates (e.g., trade create updates portfolio margin).
- Prefer optimistic locking on `portfolios.version` to avoid lost updates.
- Idempotent operations and retries for watcher-driven exits.
- Redis used as a cache only; source of truth remains in DB.

## 📋 Prerequisites

-- MongoDB (for user/portfolio/trade data)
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
- `POST /auth/login` - User login (returns JWT token in body and Authorization header)

### Market Data (auth required)
- `GET /market/live/{symbol}` - Get/auto-subscribe to live price
- `GET /market/prices` - Get all tracked prices
- `GET /market/subscriptions` - Get subscribed symbols
- `POST /market/subscribe/{symbol}` - Manual subscription
- `DELETE /market/subscriptions/{symbol}` - Unsubscribe and delete cached price
- `GET /market/status` - Service/Redis/WebSocket status

### Portfolio (auth required)
- `GET /portfolio/` - Get current user's portfolio
- `PUT /portfolio/margin` - Update margin fields
- `PUT /portfolio/pnl` - Update total P&L
- `GET /portfolio/summary` - Computed metrics summary
- `POST /portfolio/create` - Create portfolio (manual)
- `GET /portfolio/{user_id}` - Admin-only fetch by user_id

### Trades (auth required)
- `POST /trades/create` - Create trade (validates SL/TP vs entry)
- `POST /trades/exit/{trade_id}` - Exit trade (optional exit price)
- `POST /trades/exit-all` - Exit all active trades
- `GET /trades/performance` - Performance metrics
- `GET /trades/` - List trades (optional status filter)
- `GET /trades/watcher/status` - Trade watcher background service status

### WebSocket Events (auth required)
- **Auth flow**: `authenticate { token }`
- **Client → Server**: `subscribe_symbol`, `unsubscribe_symbol`
- **Server → Client**: `price_update`, `connected`, `subscribed`, `unsubscribed`, `authenticated`, `authentication_failed`

## 🔌 WebSocket Usage

Connect to WebSocket at `ws://localhost:5000/socket.io/`

```javascript
const socket = io('http://localhost:5000');

// Authenticate first
socket.emit('authenticate', { token: '<JWT_TOKEN>' });

socket.on('authenticated', () => {
  // Now listen/subscribe
  socket.on('price_update', (data) => {
    console.log(`${data.symbol}: $${data.price} at ${data.timestamp}`);
  });
  socket.emit('subscribe_symbol', { symbol: 'AAPL' });
});
```

## 🧪 Testing

- **Authentication tests**
  ```bash
  python testing/test_authentication.py
  ```

- **Market data tests**
  ```bash
  python testing/test_market_data.py
  python testing/test_market_service.py
  ```

- **Trading tests**
  ```bash
  python run_trading_tests.py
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

Additional (optional) for rate limiting if enabled:

| Variable | Description | Default |
|----------|-------------|---------|
| `RATE_LIMIT_ENABLED` | Enable request rate limiting | `false` |
| `RATE_LIMIT_RULE` | e.g., `100/minute` | `100/minute` |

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

## ⚠️ Error Handling & Validation

- **Status codes**
  - 200 OK: Success
  - 201 Created: Resource created (e.g., trades/create, portfolio/create)
  - 202 Accepted: Subscription initiated (market live first-time subscribe)
  - 400 Bad Request: Validation errors (custom Pydantic error aggregation)
  - 401 Unauthorized: Missing/invalid/expired JWT
  - 403 Forbidden: Insufficient permissions (admin-only endpoints)
  - 404 Not Found: Missing resources (e.g., portfolio not found)
  - 500 Internal Server Error: Unhandled exceptions
  - 503 Service Unavailable: Market subscribe failure (e.g., WebSocket not connected)

- **Input validation**
  - Pydantic models in `models/` enforce types and constraints
  - Additional business logic checks in `controllers/trade_controller.py` for SL/TP vs entry
  - Consistent error body: `{ "message": "Validation failed", "errors": ["field: reason", ...] }`

- **Third-party failures**
  - Graceful handling in `controllers/market_controller.py` with 503 on subscribe failure
  - Logging and safe fallbacks when Redis/Finnhub unavailable

## ⏱️ Rate Limiting (Optional)

Recommended implementation using `fastapi-limiter` with Redis:

1. Install: `pip install fastapi-limiter`
2. Initialize with Redis in app startup
3. Decorate endpoints, e.g. `@limiter.limit("100/minute")`
4. Configure via env: `RATE_LIMIT_ENABLED`, `RATE_LIMIT_RULE`

Example 429 response:

```json
{
  "detail": "Too Many Requests"
}
```

## 📁 Project Structure

```
PaperTrading/
├── controllers/          # API endpoints
│   ├── auth_controller.py
│   ├── market_controller.py
│   ├── portfolio_controller.py
│   └── trade_controller.py
├── core/                # Core configuration
│   ├── config.py
│   ├── database.py
│   ├── redis_client.py
│   └── socket.py
├── models/              # Data models
│   ├── user.py
│   ├── portfolio.py
│   └── trade.py
├── services/            # Business logic
│   ├── auth_service.py
│   ├── market_service.py
│   ├── trade_service.py
│   └── trade_watcher.py
├── repositories/        # Persistence layer
│   ├── user_repository.py
│   ├── portfolio_repository.py
│   └── trade_repository.py
├── testing/             # Test suite
│   ├── test_authentication.py
│   ├── test_market_data.py
│   ├── test_market_service.py
│   └── run_trading_tests.py
├── utils/               # Utilities
│   └── security.py
└── main.py              # Application entry point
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
