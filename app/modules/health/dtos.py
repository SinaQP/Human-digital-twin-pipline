"""Health check DTOs."""
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response DTO."""
    status: str = Field(..., description="Application status", examples=["ok"])
    mongo: str = Field(..., description="MongoDB connection status", examples=["ok"])
