"""Database schemas for ingestion module (MongoDB documents)."""
from datetime import datetime
from typing import Optional
from bson import ObjectId
from pydantic import BaseModel, Field
from app.common.types import PyObjectId


class IngestionStats(BaseModel):
    """Statistics schema for an ingestion process."""
    rows_read: int = 0
    rows_inserted: int = 0
    rows_failed: int = 0


class Ingestion(BaseModel):
    """MongoDB document schema for ingestion records."""
    _id: Optional[PyObjectId] = Field(default=None, alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    filename: str
    content_type: str
    format: str  # "long" or "wide"
    status: str = "stored_raw"
    stats: IngestionStats = Field(default_factory=IngestionStats)
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str, PyObjectId: str}


class RawMeasurement(BaseModel):
    """MongoDB document schema for raw measurement records."""
    _id: Optional[PyObjectId] = Field(default=None, alias="_id")
    ingestion_id: PyObjectId
    subject_id: str
    timestamp: datetime
    signal_name: str
    value: float
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str, PyObjectId: str}
