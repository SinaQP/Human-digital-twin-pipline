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
    
    # Compound index on (ingestion_id, subject_id, timestamp) - optimal for preprocessing queries
    await raw_measurements.create_index(
        [("ingestion_id", 1), ("subject_id", 1), ("timestamp", 1)],
        name="ingestion_subject_timestamp_idx"
    )
    
    # Index on ingestion_id (for distinct queries)
    await raw_measurements.create_index(
        [("ingestion_id", 1)],
        name="ingestion_id_idx"
    )
    
    # Indexes for processed_windows collection
    processed_windows = db.processed_windows
    
    # Compound index on (ingestion_id, subject_id, window_start)
    await processed_windows.create_index(
        [("ingestion_id", 1), ("subject_id", 1), ("window_start", 1)],
        name="ingestion_subject_window_idx"
    )
    
    # Indexes for preprocess_jobs collection
    preprocess_jobs = db.preprocess_jobs
    
    # Compound index on (ingestion_id, created_at)
    await preprocess_jobs.create_index(
        [("ingestion_id", 1), ("created_at", 1)],
        name="ingestion_created_at_idx"
    )
    
    # Indexes for training_jobs collection
    training_jobs = db.training_jobs
    
    # Compound index on (ingestion_id, preprocess_job_id, created_at)
    await training_jobs.create_index(
        [("ingestion_id", 1), ("preprocess_job_id", 1), ("created_at", 1)],
        name="ingestion_preprocess_created_at_idx"
    )
    
    # Index on status (for querying jobs by status)
    await training_jobs.create_index(
        [("status", 1)],
        name="status_idx"
    )
    
    # Index on model_id (for linking models to jobs)
    await training_jobs.create_index(
        [("model_id", 1)],
        name="model_id_idx"
    )
    
    print("MongoDB indexes initialized successfully")
