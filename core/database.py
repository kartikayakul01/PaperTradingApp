"""
Database connection and configuration using Motor (async MongoDB driver).
"""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from core.config import settings

class Database:
    client: AsyncIOMotorClient = None
    database: AsyncIOMotorDatabase = None

db = Database()

async def connect_to_mongo():
    """Create database connection"""
    print(f"Connecting to MongoDB at {settings.MONGO_URI}")
    db.client = AsyncIOMotorClient(settings.MONGO_URI)
    db.database = db.client[settings.DATABASE_NAME]
    print(f"Connected to database: {settings.DATABASE_NAME}")

async def close_mongo_connection():
    """Close database connection"""
    print("Closing MongoDB connection")
    if db.client:
        db.client.close()

def get_database() -> AsyncIOMotorDatabase:
    """Get database instance"""
    return db.database
