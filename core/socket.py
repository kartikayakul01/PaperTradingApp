"""
Flask-SocketIO initialization and configuration.
"""
import logging
from datetime import datetime
from flask import Flask, request
from flask_socketio import SocketIO, emit, disconnect
from flask_cors import CORS
from utils.security import verify_jwt_token

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app for SocketIO
flask_app = Flask(__name__)
flask_app.config['SECRET_KEY'] = 'your-secret-key'

# Enable CORS for Flask app
CORS(flask_app, resources={r"/*": {"origins": "*"}})

# Initialize SocketIO
socketio = SocketIO(
    flask_app,
    cors_allowed_origins="*",
    async_mode='threading',
    logger=True,
    engineio_logger=True
)

# Store connected clients and their subscriptions
connected_clients = {}
symbol_subscriptions = {}  # symbol -> set of client_ids

def authenticate_websocket_user(auth_data):
    """
    Authenticate WebSocket user using JWT token.
    
    Args:
        auth_data: Dictionary containing authentication data
        
    Returns:
        User data if authentication successful, None otherwise
    """
    try:
        token = auth_data.get('token')
        if not token:
            return None
        
        # Remove 'Bearer ' prefix if present
        if token.startswith('Bearer '):
            token = token[7:]
        
        # Verify JWT token
        payload = verify_jwt_token(token)
        
        if not payload:
            return None
        
        # Extract user information
        user_data = {
            "client_id": payload.get("client_id"),
            "email": payload.get("email"),
            "role": payload.get("role", "user")
        }
        
        # Validate required fields
        if not user_data["client_id"] or not user_data["email"]:
            return None
        
        return user_data
        
    except Exception as e:
        logger.error(f"WebSocket authentication error: {e}")
        return None

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    client_id = request.sid if 'request' in globals() else 'unknown'
    connected_clients[client_id] = {
        'connected_at': datetime.now(),
        'subscriptions': set(),
        'authenticated': False,
        'user_data': None
    }
    logger.info(f"Client {client_id} connected")
    emit('connected', {
        'status': 'Connected to Paper Trading WebSocket',
        'message': 'Please authenticate using the "authenticate" event with your JWT token'
    })

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    client_id = request.sid if 'request' in globals() else 'unknown'
    
    # Clean up subscriptions
    if client_id in connected_clients:
        client_subscriptions = connected_clients[client_id]['subscriptions']
        for symbol in client_subscriptions:
            if symbol in symbol_subscriptions:
                symbol_subscriptions[symbol].discard(client_id)
                if not symbol_subscriptions[symbol]:
                    del symbol_subscriptions[symbol]
        
        del connected_clients[client_id]
    
    logger.info(f"Client {client_id} disconnected")

@socketio.on('authenticate')
def handle_authenticate(data):
    """Handle client authentication."""
    client_id = request.sid if 'request' in globals() else 'unknown'
    
    # Authenticate user
    user_data = authenticate_websocket_user(data)
    
    if user_data:
        # Update client data
        if client_id in connected_clients:
            connected_clients[client_id]['authenticated'] = True
            connected_clients[client_id]['user_data'] = user_data
        
        logger.info(f"Client {client_id} authenticated as {user_data['email']}")
        emit('authenticated', {
            'status': 'success',
            'message': f"Authenticated as {user_data['email']}",
            'user': {
                'email': user_data['email'],
                'client_id': user_data['client_id'],
                'role': user_data['role']
            }
        })
    else:
        logger.warning(f"Authentication failed for client {client_id}")
        emit('authentication_failed', {
            'status': 'error',
            'message': 'Invalid or missing JWT token'
        })
        # Optionally disconnect unauthenticated clients after a timeout
        # disconnect()

def require_authentication(f):
    """Decorator to require authentication for WebSocket events."""
    def wrapper(*args, **kwargs):
        client_id = request.sid if 'request' in globals() else 'unknown'
        
        if client_id not in connected_clients or not connected_clients[client_id]['authenticated']:
            emit('error', {
                'message': 'Authentication required. Please authenticate first.',
                'event': f.__name__
            })
            return
        
        return f(*args, **kwargs)
    
    wrapper.__name__ = f.__name__
    return wrapper

@socketio.on('subscribe_symbol')
@require_authentication
def handle_subscribe_symbol(data):
    """Handle symbol subscription from client."""
    client_id = request.sid if 'request' in globals() else 'unknown'
    symbol = data.get('symbol')
    
    if not symbol:
        emit('error', {'message': 'Symbol is required'})
        return
    
    # Add client to symbol subscription
    if symbol not in symbol_subscriptions:
        symbol_subscriptions[symbol] = set()
    symbol_subscriptions[symbol].add(client_id)
    
    # Add symbol to client's subscriptions
    if client_id in connected_clients:
        connected_clients[client_id]['subscriptions'].add(symbol)
    
    # Log with user information
    user_email = connected_clients[client_id]['user_data']['email'] if client_id in connected_clients else 'unknown'
    logger.info(f"User {user_email} (Client {client_id}) subscribed to {symbol}")
    emit('subscribed', {'symbol': symbol, 'status': 'subscribed'})

@socketio.on('unsubscribe_symbol')
@require_authentication
def handle_unsubscribe_symbol(data):
    """Handle symbol unsubscription from client."""
    client_id = request.sid if 'request' in globals() else 'unknown'
    symbol = data.get('symbol')
    
    if not symbol:
        emit('error', {'message': 'Symbol is required'})
        return
    
    # Remove client from symbol subscription
    if symbol in symbol_subscriptions:
        symbol_subscriptions[symbol].discard(client_id)
        if not symbol_subscriptions[symbol]:
            del symbol_subscriptions[symbol]
    
    # Remove symbol from client's subscriptions
    if client_id in connected_clients:
        connected_clients[client_id]['subscriptions'].discard(symbol)
    
    # Log with user information
    user_email = connected_clients[client_id]['user_data']['email'] if client_id in connected_clients else 'unknown'
    logger.info(f"User {user_email} (Client {client_id}) unsubscribed from {symbol}")
    emit('unsubscribed', {'symbol': symbol, 'status': 'unsubscribed'})

def broadcast_price_update(symbol: str, price: float, timestamp: str = None):
    """Broadcast price update to all subscribed clients."""
    if symbol in symbol_subscriptions:
        update_data = {
            'symbol': symbol,
            'price': price,
            'timestamp': timestamp or datetime.now().isoformat()
        }
        
        # Emit to all clients subscribed to this symbol
        for client_id in symbol_subscriptions[symbol]:
            socketio.emit('price_update', update_data, room=client_id)
        
        logger.info(f"Broadcasted price update for {symbol}: ${price}")

def get_connected_clients_count():
    """Get the number of connected clients."""
    return len(connected_clients)

def get_symbol_subscriptions():
    """Get current symbol subscriptions."""
    return dict(symbol_subscriptions)
