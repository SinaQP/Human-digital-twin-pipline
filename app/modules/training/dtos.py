"""API DTOs (Data Transfer Objects) for training module."""
from datetime import datetime
from typing import Optional
from pydantic import Field
from app.common.types import PyObjectId
from app.common.dtos import MongoDTO, WithId


class TrainingJobConfig(MongoDTO):
    """Configuration DTO for training jobs (nested DTO)."""
    model_type: str = Field(..., description="Model type", examples=["ridge", "linear"])
    target_key: str = Field(default="HR_next", description="Target key for prediction", examples=["HR_next"])
    train_ratio: float = Field(default=0.8, description="Training data ratio (0.0-1.0)", examples=[0.8])


class TrainingJobStats(MongoDTO):
    """Statistics DTO for training jobs (nested DTO)."""
    train_rows: int = Field(default=0, description="Number of training rows", examples=[1000])
    test_rows: int = Field(default=0, description="Number of test rows", examples=[250])


class TrainingJobMetrics(MongoDTO):
    """Metrics DTO for training jobs (nested DTO)."""
    mae: Optional[float] = Field(default=None, description="Mean Absolute Error", examples=[2.5])
    rmse: Optional[float] = Field(default=None, description="Root Mean Squared Error", examples=[3.2])


class TrainingJobBase(MongoDTO):
    """Base DTO containing shared fields for TrainingJob."""
    ingestion_id: PyObjectId = Field(..., description="Reference to ingestion record", examples=["507f1f77bcf86cd799439011"])
    preprocess_job_id: PyObjectId = Field(..., description="Reference to preprocess job record", examples=["507f1f77bcf86cd799439012"])
    config: TrainingJobConfig = Field(..., description="Training job configuration")


class TrainingJobCreate(TrainingJobBase):
    """DTO for creating a training job."""
    pass


class TrainingJobOut(WithId, TrainingJobBase):
    """DTO for training job responses."""
    created_at: datetime = Field(..., description="Job creation timestamp")
    status: str = Field(..., description="Job status", examples=["queued", "running", "done", "failed"])
    stats: TrainingJobStats = Field(..., description="Training statistics")
    metrics: TrainingJobMetrics = Field(..., description="Training metrics")
    model_id: Optional[PyObjectId] = Field(default=None, description="Reference to trained model", examples=[None])
    error: Optional[str] = Field(default=None, description="Error message if job failed", examples=[None])


class ModelBase(MongoDTO):
    """Base DTO containing shared fields for Model (empty for now)."""
    pass


class ModelCreate(ModelBase):
    """DTO for creating a model (empty for now)."""
    pass


class ModelOut(WithId, ModelBase):
    """DTO for model responses (empty for now)."""
    created_at: datetime = Field(..., description="Model creation timestamp")


class TrainRunRequestBase(MongoDTO):
    """Base DTO containing shared fields for TrainRunRequest."""
    ingestion_id: PyObjectId = Field(..., description="Reference to ingestion record", examples=["507f1f77bcf86cd799439011"])
    preprocess_job_id: PyObjectId = Field(..., description="Reference to preprocess job record", examples=["507f1f77bcf86cd799439012"])
    model_type: str = Field(default="ridge", description="Model type", examples=["ridge", "linear"])
    target_key: str = Field(default="HR_next", description="Target key for prediction", examples=["HR_next"])
    train_ratio: float = Field(default=0.8, description="Training data ratio (0.0-1.0)", examples=[0.8])


class TrainRunRequest(TrainRunRequestBase):
    """DTO for creating and running a training job."""
    pass


class TrainRunResponse(MongoDTO):
    """DTO for training job creation response."""
    training_job_id: PyObjectId = Field(..., description="ID of the created training job", examples=["6570a1b2c3d4e5f6a7b8c9d0"])
    status: str = Field(..., description="Initial job status", examples=["queued"])


class PrepareDatasetResponse(MongoDTO):
    """DTO for dataset preparation response."""
    job_id: PyObjectId = Field(..., description="Training job ID", examples=["6570a1b2c3d4e5f6a7b8c9d0"])
    train_rows: int = Field(..., description="Number of training rows", examples=[48])
    test_rows: int = Field(..., description="Number of test rows", examples=[12])
    status: str = Field(..., description="Job status after preparation", examples=["prepared"])
