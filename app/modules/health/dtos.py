"""Health check DTOs."""
from pydantic import Field
from app.common.dtos import MongoDTO


class HealthResponse(MongoDTO):
    """Health check response DTO."""
    status: str = Field(..., description="Application status", examples=["ok"])
    mongo: str = Field(..., description="MongoDB connection status", examples=["ok"])
