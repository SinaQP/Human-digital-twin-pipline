"""Health check service."""
from app.database import mongodb


class HealthService:
    """Service for checking application and database health status."""
    
    async def check_health(self) -> dict[str, str]:
        status = "ok"
        mongo_status = await self._check_mongo_connection()
        
        return {
            "status": status,
            "mongo": mongo_status
        }
    
    async def _check_mongo_connection(self) -> str:
        is_mongo_connected = mongodb.client is not None and mongodb.database is not None
        if not is_mongo_connected:
            return "error"
        
        try:
            await mongodb.client.admin.command('ping')
            return "ok"
        except Exception:
            return "error"


_health_service = HealthService()


async def check_health() -> dict[str, str]:
    return await _health_service.check_health()
