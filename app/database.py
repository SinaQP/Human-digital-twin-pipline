"""Database connection and configuration."""
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure
from typing import Optional


class MongoDB:
    """MongoDB database connection manager."""
    
    client: Optional[AsyncIOMotorClient] = None
    database = None


mongodb = MongoDB()


async def connect_to_mongo(connection_string: str = "mongodb://localhost:27017", database_name: str = "human_digital_twin"):
    """Connect to MongoDB."""
    try:
        mongodb.client = AsyncIOMotorClient(connection_string)
        mongodb.database = mongodb.client[database_name]
        # Test the connection
        await mongodb.client.admin.command('ping')
        print(f"Connected to MongoDB: {database_name}")
    except ConnectionFailure as e:
        print(f"Failed to connect to MongoDB: {e}")
        raise


async def close_mongo_connection():
    """Close MongoDB connection."""
    if mongodb.client:
        mongodb.client.close()
        print("MongoDB connection closed")


def get_database():
    """Get the database instance."""
    if mongodb.database is None:
        raise RuntimeError("Database not initialized. Call connect_to_mongo first.")
    return mongodb.database


async def initialize_indexes():
    """Initialize MongoDB indexes for collections."""
    db = get_database()
    
    # Indexes for raw_measurements collection
    raw_measurements = db.raw_measurements
    
    # Compound index on (subject_id, timestamp)
    await raw_measurements.create_index(
        [("subject_id", 1), ("timestamp", 1)],
        name="subject_timestamp_idx"
    )
    
    # Index on ingestion_id
    await raw_measurements.create_index(
        [("ingestion_id", 1)],
        name="ingestion_id_idx"
    )
    
    print("MongoDB indexes initialized successfully")
