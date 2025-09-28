# Paper Trading API

A FastAPI backend application for paper trading with user authentication and portfolio management.

## Features

- User registration with validation
- Password hashing using bcrypt
- MongoDB integration with Motor (async driver)
- Clean layered architecture
- Environment-based configuration
- Comprehensive error handling and logging

## Tech Stack

- **FastAPI** - Modern, fast web framework for building APIs
- **Motor** - Async MongoDB driver
- **Pydantic** - Data validation using Python type annotations
- **bcrypt** - Password hashing
- **python-dotenv** - Environment variable management

## Project Structure

```
PaperTrading/
├── main.py                     # Application entry point
├── requirements.txt            # Python dependencies
├── .env                       # Environment variables
├── .env.example              # Environment variables template
├── README.md                 # This file
├── core/
│   ├── __init__.py
│   ├── config.py             # Configuration settings
│   └── database.py           # Database connection
├── models/
│   ├── __init__.py
│   ├── user.py               # User Pydantic models
│   └── portfolio.py          # Portfolio Pydantic models
├── repositories/
│   ├── __init__.py
│   ├── user_repository.py    # User database operations
│   └── portfolio_repository.py # Portfolio database operations
├── services/
│   ├── __init__.py
│   └── auth_service.py       # Authentication business logic
├── controllers/
│   ├── __init__.py
│   └── auth_controller.py    # Authentication API endpoints
└── utils/
    ├── __init__.py
    └── security.py           # Password hashing utilities
```

## Setup Instructions

### Prerequisites

- Python 3.8+
- MongoDB (running locally or accessible via connection string)

### Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd "E:\react project\PaperTrading"
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   # source venv/bin/activate  # On macOS/Linux
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   - Copy `.env.example` to `.env`
   - Update the values in `.env` as needed:
   ```env
   MONGO_URI=mongodb://localhost:27017
   DATABASE_NAME=paper_trading
   JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production
   ```

5. **Start MongoDB:**
   - Make sure MongoDB is running on your system
   - Default connection: `mongodb://localhost:27017`

6. **Run the application:**
   ```bash
   python main.py
   ```
   
   Or using uvicorn directly:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 5000
   ```

The API will be available at `http://localhost:5000`

## API Documentation

Once the application is running, you can access:

- **Interactive API docs (Swagger UI):** `http://localhost:5000/docs`
- **Alternative API docs (ReDoc):** `http://localhost:5000/redoc`

## API Endpoints

### POST /auth/register

Register a new user with portfolio creation.

**Request Body:**
```json
{
  "client_id": "unique_client_id",
  "name": "John Doe",
  "email": "john.doe@example.com",
  "phone": "1234567890",
  "password": "secure_password",
  "initial_amount": 10000.0
}
```

**Validation Rules:**
- `client_id`: Must be unique
- `name`: Letters and spaces only
- `phone`: Exactly 10 digits
- `email`: Valid email format
- `password`: Non-empty string
- `initial_amount`: Non-negative number

**Success Response (200):**
```json
{
  "message": "User created successfully"
}
```

**Error Response (400):**
```json
{
  "detail": "Client ID already exists"
}
```

## Database Schema

### Users Collection
```json
{
  "_id": "ObjectId",
  "client_id": "string (unique)",
  "name": "string",
  "email": "string (unique)",
  "phone": "string",
  "password_hash": "string",
  "role": "user"
}
```

### Portfolios Collection
```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId (reference to users)",
  "available_margin": "number",
  "utilized_margin": "number",
  "total_pnl": "number"
}
```

## Development

### Running in Development Mode

The application includes auto-reload functionality when running with:
```bash
python main.py
```

### Error Handling

The application includes comprehensive error handling:
- Input validation errors return 400 status codes
- Duplicate entries return 400 status codes with specific messages
- Server errors return 500 status codes
- All errors are logged to the console with detailed information

### Logging

Registration attempts are logged to the console:
- Success: `"User registered successfully: client_id=<id>"`
- Failure: `"Registration failed for client_id=<id>: <reason>"`

## Security Features

- Passwords are hashed using bcrypt with salt
- Environment variables for sensitive configuration
- Input validation using Pydantic models
- Proper HTTP status codes and error messages

## Future Enhancements

- JWT token-based authentication
- User login endpoint
- Password reset functionality
- Role-based access control
- Portfolio management endpoints
- Trading functionality

## Troubleshooting

### Common Issues

1. **MongoDB Connection Error:**
   - Ensure MongoDB is running
   - Check the `MONGO_URI` in your `.env` file
   - Verify network connectivity

2. **Import Errors:**
   - Make sure all dependencies are installed: `pip install -r requirements.txt`
   - Verify you're in the correct directory

3. **Port Already in Use:**
   - Change the port in `main.py` or kill the process using port 5000

### Logs

Check the console output for detailed error messages and registration logs.
