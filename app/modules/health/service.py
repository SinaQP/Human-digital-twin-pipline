"""Health check service."""
from app.database import mongodb


async def check_health() -> dict[str, str]:
    """
    Check application and MongoDB health status.
    
    Returns:
        Dictionary with 'status' and 'mongo' keys indicating health status.
    """
    status = "ok"
    mongo_status = "ok"
    
    # Check MongoDB connection
    if mongodb.client is None or mongodb.database is None:
        mongo_status = "error"
    else:
        try:
            # Ping MongoDB to verify connection
            await mongodb.client.admin.command('ping')
        except Exception:
            mongo_status = "error"
    
    return {
        "status": status,
        "mongo": mongo_status
    }
