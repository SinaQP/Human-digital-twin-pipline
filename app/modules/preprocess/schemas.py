"""Database schemas for preprocess module (MongoDB documents)."""
from datetime import datetime
from typing import Optional, Dict, List
from bson import ObjectId
from pydantic import BaseModel, Field, ConfigDict
from app.common.types import PyObjectId


class PreprocessJobConfig(BaseModel):
    """Configuration schema for preprocessing jobs."""
    window_size_sec: int
    step_sec: int
    target_signal: str
    aggregations: List[str] = Field(default_factory=lambda: ["mean", "std", "min", "max", "last"])


class PreprocessJobStats(BaseModel):
    """Statistics schema for preprocessing jobs."""
    subjects: int = 0
    windows_written: int = 0
    rows_read: int = 0
    raw_docs_total: int = 0
    window_docs_scanned: int = 0
    feature_keys: List[str] = Field(default_factory=list, description="Sorted list of all feature keys generated")


class PreprocessJob(BaseModel):
    """MongoDB document schema for preprocessing job records."""
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    ingestion_id: PyObjectId
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "queued"  # queued|running|done|failed
    config: PreprocessJobConfig
    stats: PreprocessJobStats = Field(default_factory=PreprocessJobStats)
    error: Optional[str] = None
    
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str, PyObjectId: str}
    )


class ProcessedWindow(BaseModel):
    """MongoDB document schema for processed window records."""
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    ingestion_id: PyObjectId
    subject_id: str
    window_start: datetime
    window_end: datetime
    features: Dict[str, float] = Field(default_factory=dict, description="Dynamic features dictionary (e.g., {'HR_mean': 79.0, 'HR_std': 1.0, 'EDA_mean': 0.11})")
    target: Dict[str, float] = Field(default_factory=dict, description="Dynamic target dictionary (e.g., {'HR_next': 81.0})")
    
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str, PyObjectId: str}
    )
