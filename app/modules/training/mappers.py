"""Mappers between DB schemas and API DTOs for training module."""
from app.modules.training.schemas import (
    TrainingJob,
    TrainingJobConfig as TrainingJobConfigSchema,
    TrainingJobStats as TrainingJobStatsSchema,
    TrainingJobMetrics as TrainingJobMetricsSchema,
    Model
)
from app.modules.training.dtos import (
    TrainingJobCreate,
    TrainingJobOut,
    TrainingJobConfig as TrainingJobConfigDTO,
    TrainingJobStats as TrainingJobStatsDTO,
    TrainingJobMetrics as TrainingJobMetricsDTO,
    ModelCreate,
    ModelOut,
    TrainRunRequest
)
from app.modules.training.constants import JOB_STATUS_QUEUED
from app.common.types import PyObjectId


def from_training_job_create(dto: TrainingJobCreate) -> TrainingJob:
    return TrainingJob(
        ingestion_id=dto.ingestion_id,
        preprocess_job_id=dto.preprocess_job_id,
        config=TrainingJobConfigSchema(
            model_type=dto.config.model_type,
            target_key=dto.config.target_key,
            train_ratio=dto.config.train_ratio
        ),
        stats=TrainingJobStatsSchema(),
        metrics=TrainingJobMetricsSchema()
    )


def to_training_job_out(schema: TrainingJob) -> TrainingJobOut:
    return TrainingJobOut(
        id=schema.id,
        created_at=schema.created_at,
        status=schema.status,
        ingestion_id=schema.ingestion_id,
        preprocess_job_id=schema.preprocess_job_id,
        config=TrainingJobConfigDTO(
            model_type=schema.config.model_type,
            target_key=schema.config.target_key,
            train_ratio=schema.config.train_ratio
        ),
        stats=TrainingJobStatsDTO(
            train_rows=schema.stats.train_rows,
            test_rows=schema.stats.test_rows
        ),
        metrics=TrainingJobMetricsDTO(
            mae=schema.metrics.mae,
            rmse=schema.metrics.rmse
        ),
        model_id=schema.model_id,
        error=schema.error
    )


def from_model_create(dto: ModelCreate) -> Model:
    return Model()


def to_model_out(schema: Model) -> ModelOut:
    from app.modules.training.dtos import ModelMetrics as ModelMetricsDTO
    
    return ModelOut(
        id=schema.id,
        created_at=schema.created_at,
        ingestion_id=schema.ingestion_id,
        preprocess_job_id=schema.preprocess_job_id,
        model_type=schema.model_type,
        feature_keys=schema.feature_keys,
        target_key=schema.target_key,
        metrics=ModelMetricsDTO(
            mae=schema.metrics.mae,
            rmse=schema.metrics.rmse
        ),
        artifact_path=schema.artifact_path
    )


def from_train_run_request(request: TrainRunRequest) -> TrainingJob:
    config = TrainingJobConfigSchema(
        model_type=request.model_type,
        target_key=request.target_key,
        train_ratio=request.train_ratio
    )
    
    return TrainingJob(
        ingestion_id=request.ingestion_id,
        preprocess_job_id=request.preprocess_job_id,
        status=JOB_STATUS_QUEUED,
        config=config,
        stats=TrainingJobStatsSchema(),
        metrics=TrainingJobMetricsSchema()
    )
