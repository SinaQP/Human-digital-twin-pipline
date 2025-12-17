"""API DTOs (Data Transfer Objects) for ingestion module."""
from datetime import datetime
from pydantic import Field
from app.common.types import PyObjectId
from app.common.dtos import MongoDTO, WithId


class IngestionStats(MongoDTO):
    """Statistics for an ingestion process (nested DTO)."""
    rows_read: int = Field(default=0, description="Number of rows read from the file", examples=[100])
    rows_inserted: int = Field(default=0, description="Number of rows successfully inserted", examples=[95])
    rows_failed: int = Field(default=0, description="Number of rows that failed to insert", examples=[5])


class IngestionBase(MongoDTO):
    """Base DTO containing shared fields for Ingestion."""
    filename: str = Field(..., description="Name of the uploaded file", examples=["data.csv"])
    content_type: str = Field(..., description="MIME type of the file", examples=["text/csv"])
    format: str = Field(..., description="Data format: 'long' or 'wide'", examples=["long"])


class IngestionCreate(IngestionBase):
    """DTO for creating a new ingestion record."""
    pass


class IngestionOut(WithId, IngestionBase):
    """DTO for ingestion output."""
    created_at: datetime = Field(..., description="Timestamp when the ingestion was created")
    status: str = Field(..., description="Current status of the ingestion", examples=["stored_raw"])
    stats: IngestionStats = Field(..., description="Ingestion statistics")


class RawMeasurementBase(MongoDTO):
    """Base DTO containing shared fields for RawMeasurement."""
    ingestion_id: PyObjectId = Field(..., description="Reference to the ingestion record")
    subject_id: str = Field(..., description="Subject identifier", examples=["S01"])
    timestamp: datetime = Field(..., description="Measurement timestamp")
    signal_name: str = Field(..., description="Name of the signal", examples=["HR"])
    value: float = Field(..., description="Measurement value", examples=[78.0])


class RawMeasurementCreate(RawMeasurementBase):
    """DTO for creating a raw measurement record."""
    pass


class RawMeasurementOut(WithId, RawMeasurementBase):
    """DTO for raw measurement output."""
    pass


class UploadResponse(MongoDTO):
    """Response DTO for file upload endpoint."""
    ingestion_id: PyObjectId = Field(..., description="ID of the created ingestion record", examples=["656a1234567890abcdef1234"])
    rows_read: int = Field(..., description="Number of rows read from the file", examples=[12000])
    rows_inserted: int = Field(..., description="Number of rows successfully inserted", examples=[11980])
    rows_failed: int = Field(..., description="Number of rows that failed to insert", examples=[20])
