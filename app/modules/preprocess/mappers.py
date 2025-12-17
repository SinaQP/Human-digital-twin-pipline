"""Mapping functions between database schemas and DTOs."""
from app.modules.preprocess.schemas import (
    PreprocessJob,
    PreprocessJobConfig as PreprocessJobConfigSchema,
    PreprocessJobStats as PreprocessJobStatsSchema,
    ProcessedWindow,
)
from app.modules.preprocess.dtos import (
    PreprocessJobCreate,
    PreprocessJobOut,
    PreprocessJobConfig,
    PreprocessJobStats,
    ProcessedWindowOut,
)


def to_preprocess_job_config_dto(schema: PreprocessJobConfigSchema) -> PreprocessJobConfig:
    """Convert PreprocessJobConfig schema to DTO."""
    return PreprocessJobConfig(
        window_size_sec=schema.window_size_sec,
        step_sec=schema.step_sec,
        target_signal=schema.target_signal,
        aggregations=schema.aggregations,
    )


def to_preprocess_job_config_schema(dto: PreprocessJobConfig) -> PreprocessJobConfigSchema:
    """Convert PreprocessJobConfig DTO to schema."""
    return PreprocessJobConfigSchema(
        window_size_sec=dto.window_size_sec,
        step_sec=dto.step_sec,
        target_signal=dto.target_signal,
        aggregations=dto.aggregations,
    )


def to_preprocess_job_stats_dto(schema: PreprocessJobStatsSchema) -> PreprocessJobStats:
    """Convert PreprocessJobStats schema to DTO."""
    return PreprocessJobStats(
        subjects=schema.subjects,
        windows_written=schema.windows_written,
        rows_read=schema.rows_read,
        raw_docs_total=schema.raw_docs_total,
        window_docs_scanned=schema.window_docs_scanned,
        feature_keys=schema.feature_keys,
    )


def to_preprocess_job_stats_schema(dto: PreprocessJobStats) -> PreprocessJobStatsSchema:
    """Convert PreprocessJobStats DTO to schema."""
    return PreprocessJobStatsSchema(
        subjects=dto.subjects,
        windows_written=dto.windows_written,
        rows_read=dto.rows_read,
        raw_docs_total=dto.raw_docs_total,
        window_docs_scanned=dto.window_docs_scanned,
        feature_keys=dto.feature_keys,
    )


def to_preprocess_job_dto(schema: PreprocessJob) -> PreprocessJobOut:
    """Convert PreprocessJob schema to DTO."""
    return PreprocessJobOut(
        id=schema.id,
        ingestion_id=schema.ingestion_id,
        created_at=schema.created_at,
        status=schema.status,
        config=to_preprocess_job_config_dto(schema.config),
        stats=to_preprocess_job_stats_dto(schema.stats),
        error=schema.error,
    )


def from_preprocess_job_create(dto: PreprocessJobCreate) -> PreprocessJob:
    """Convert PreprocessJobCreate DTO to schema."""
    from app.modules.preprocess.constants import JOB_STATUS_QUEUED
    
    return PreprocessJob(
        ingestion_id=dto.ingestion_id,
        status=JOB_STATUS_QUEUED,
        config=to_preprocess_job_config_schema(dto.config),
        stats=PreprocessJobStatsSchema(),
    )


def to_processed_window_dto(schema: ProcessedWindow) -> ProcessedWindowOut:
    """Convert ProcessedWindow schema to DTO."""
    return ProcessedWindowOut(
        id=schema.id,
        ingestion_id=schema.ingestion_id,
        subject_id=schema.subject_id,
        window_start=schema.window_start,
        window_end=schema.window_end,
        features=schema.features,
        target=schema.target,
    )
