"""Database schemas for training module (MongoDB documents)."""
from datetime import datetime
from typing import Optional, List, Dict
from bson import ObjectId
from pydantic import BaseModel, Field, ConfigDict
from app.common.types import PyObjectId


class TrainingJobConfig(BaseModel):
    """Configuration schema for training jobs."""
    model_type: str = Field(..., description="Model type: 'ridge' or 'linear'")
    target_key: str = Field(default="HR_next", description="Target key for prediction")
    train_ratio: float = Field(default=0.8, description="Training data ratio (0.0-1.0)")


class TrainingJobStats(BaseModel):
    """Statistics schema for training jobs."""
    train_rows: int = 0
    test_rows: int = 0


class TrainingJobMetrics(BaseModel):
    """Metrics schema for training jobs."""
    mae: Optional[float] = None
    rmse: Optional[float] = None


class TrainingJob(BaseModel):
    """MongoDB document schema for training job records."""
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = Field(default="queued", description="Job status: queued|running|done|failed")
    ingestion_id: PyObjectId = Field(..., description="Reference to ingestion record")
    preprocess_job_id: PyObjectId = Field(..., description="Reference to preprocess job record")
    config: TrainingJobConfig = Field(..., description="Training job configuration")
    stats: TrainingJobStats = Field(default_factory=TrainingJobStats, description="Training statistics")
    metrics: TrainingJobMetrics = Field(default_factory=TrainingJobMetrics, description="Training metrics")
    model_id: Optional[PyObjectId] = Field(default=None, description="Reference to trained model (null for now)")
    error: Optional[str] = Field(default=None, description="Error message if job failed")
    
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str, PyObjectId: str}
    )


class ModelMetrics(BaseModel):
    """Metrics schema for models."""
    mae: Optional[float] = None
    rmse: Optional[float] = None


class Model(BaseModel):
    """MongoDB document schema for model records."""
    id: Optional[PyObjectId] = Field(default=None, alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    ingestion_id: PyObjectId = Field(..., description="Reference to ingestion record")
    preprocess_job_id: PyObjectId = Field(..., description="Reference to preprocess job record")
    model_type: str = Field(..., description="Model type", examples=["ridge", "linear"])
    feature_keys: List[str] = Field(default_factory=list, description="Ordered list of feature keys")
    target_key: str = Field(..., description="Target key for prediction", examples=["HR_next"])
    metrics: ModelMetrics = Field(default_factory=ModelMetrics, description="Model metrics")
    artifact_path: str = Field(..., description="Path to saved model artifact", examples=["artifacts/models/6570a1b2c3d4e5f6a7b8c9d0.joblib"])
    
    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str, PyObjectId: str}
    )
