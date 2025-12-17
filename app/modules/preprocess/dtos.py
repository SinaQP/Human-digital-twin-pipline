"""API DTOs for preprocess module."""
from datetime import datetime
from typing import Optional, Dict, List
from pydantic import Field
from app.common.dtos import MongoDTO, WithId
from app.common.types import PyObjectId


class PreprocessJobConfig(MongoDTO):
    """Configuration DTO for preprocessing jobs (nested DTO)."""
    window_size_sec: int = Field(..., description="Window size in seconds", examples=[60])
    step_sec: int = Field(..., description="Step size in seconds", examples=[60])
    target_signal: str = Field(..., description="Target signal name", examples=["HR"])
    aggregations: List[str] = Field(
        default_factory=lambda: ["mean", "std", "min", "max", "last"],
        description="List of aggregation functions to apply",
        examples=[["mean", "std", "min", "max", "last"]]
    )


class PreprocessJobStats(MongoDTO):
    """Statistics DTO for preprocessing jobs (nested DTO)."""
    subjects: int = Field(default=0, description="Number of subjects processed", examples=[0])
    windows_written: int = Field(default=0, description="Number of windows written", examples=[0])
    rows_read: int = Field(default=0, description="Number of rows read (deprecated, use window_docs_scanned)", examples=[0])
    raw_docs_total: int = Field(default=0, description="Total number of raw documents in ingestion", examples=[360])
    window_docs_scanned: int = Field(default=0, description="Total number of raw documents scanned across all windows (may include duplicates if windows overlap)", examples=[360])
    feature_keys: List[str] = Field(
        default_factory=list,
        description="Sorted list of all feature keys generated",
        examples=[["HR_mean", "HR_std", "HR_min", "HR_max", "HR_last", "EDA_mean", "EDA_last"]]
    )


class PreprocessJobBase(MongoDTO):
    """Base DTO containing shared fields for PreprocessJob."""
    ingestion_id: PyObjectId = Field(..., description="Reference to ingestion record", examples=["507f1f77bcf86cd799439011"])
    config: PreprocessJobConfig = Field(..., description="Job configuration")


class PreprocessJobCreate(PreprocessJobBase):
    """DTO for creating preprocessing jobs."""
    pass


class PreprocessJobOut(WithId, PreprocessJobBase):
    """DTO for preprocessing job responses."""
    created_at: datetime = Field(..., description="Job creation timestamp")
    status: str = Field(..., description="Job status", examples=["queued", "running", "done", "failed"])
    stats: PreprocessJobStats = Field(..., description="Job statistics")
    error: Optional[str] = Field(default=None, description="Error message if job failed", examples=[None])


class ProcessedWindowBase(MongoDTO):
    """Base DTO containing shared fields for ProcessedWindow."""
    ingestion_id: PyObjectId = Field(..., description="Reference to ingestion record", examples=["507f1f77bcf86cd799439011"])
    subject_id: str = Field(..., description="Subject identifier", examples=["S01"])
    window_start: datetime = Field(..., description="Window start timestamp", examples=["2025-01-01T10:00:00Z"])
    window_end: datetime = Field(..., description="Window end timestamp", examples=["2025-01-01T10:01:00Z"])
    features: Dict[str, float] = Field(
        default_factory=dict,
        description="Dynamic features dictionary with signal statistics (e.g., {'HR_mean': 79.0, 'HR_std': 1.0, 'HR_min': 78.0, 'HR_max': 80.0, 'HR_last': 80.0, 'EDA_mean': 0.11, 'EDA_last': 0.10})",
        examples=[{"HR_mean": 79.0, "HR_std": 1.0, "HR_min": 78.0, "HR_max": 80.0, "HR_last": 80.0, "EDA_mean": 0.11, "EDA_last": 0.10}]
    )
    target: Dict[str, float] = Field(
        default_factory=dict,
        description="Dynamic target dictionary with next signal values (e.g., {'HR_next': 81.0})",
        examples=[{"HR_next": 81.0}]
    )


class ProcessedWindowOut(WithId, ProcessedWindowBase):
    """DTO for processed window responses."""
    pass


class PreprocessRunRequestBase(MongoDTO):
    """Base DTO containing shared fields for PreprocessRunRequest."""
    ingestion_id: PyObjectId = Field(..., description="Reference to ingestion record", examples=["656a1f0c2b6d9a2f4d2b1c90"])
    window_size_sec: int = Field(..., description="Window size in seconds", examples=[60])
    step_sec: int = Field(..., description="Step size in seconds", examples=[60])
    aggregations: List[str] = Field(
        default_factory=lambda: ["mean", "std", "min", "max", "last"],
        description="List of aggregation functions to apply",
        examples=[["mean", "std", "min", "max", "last"]]
    )


class PreprocessRunRequest(PreprocessRunRequestBase):
    """DTO for creating and running a preprocessing job."""
    pass


class PreprocessRunResponse(MongoDTO):
    """DTO for preprocessing job creation response."""
    job_id: PyObjectId = Field(..., description="ID of the created preprocessing job", examples=["6570a1b2c3d4e5f6a7b8c9d0"])
    status: str = Field(..., description="Initial job status", examples=["queued"])


class ProcessedCountResponse(MongoDTO):
    """DTO for processed windows count response."""
    count: int = Field(..., description="Number of processed windows", examples=[1250])
