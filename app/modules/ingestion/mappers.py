"""Mapping functions between database schemas and DTOs."""
from app.modules.ingestion.schemas import (
    Ingestion,
    IngestionStats as IngestionStatsSchema,
    RawMeasurement,
)
from app.modules.ingestion.dtos import (
    IngestionCreate,
    IngestionOut,
    IngestionStats,
    RawMeasurementCreate,
    RawMeasurementOut,
)


def to_ingestion_stats_dto(schema: IngestionStatsSchema) -> IngestionStats:
    """Convert IngestionStats schema to IngestionStats DTO."""
    return IngestionStats(
        rows_read=schema.rows_read,
        rows_inserted=schema.rows_inserted,
        rows_failed=schema.rows_failed,
    )


def to_ingestion_stats_schema(dto: IngestionStats) -> IngestionStatsSchema:
    """Convert IngestionStats DTO to IngestionStats schema."""
    return IngestionStatsSchema(
        rows_read=dto.rows_read,
        rows_inserted=dto.rows_inserted,
        rows_failed=dto.rows_failed,
    )


def to_ingestion_dto(schema: Ingestion) -> IngestionOut:
    """Convert Ingestion schema to IngestionOut DTO."""
    return IngestionOut(
        id=schema._id,
        created_at=schema.created_at,
        filename=schema.filename,
        content_type=schema.content_type,
        format=schema.format,
        status=schema.status,
        stats=to_ingestion_stats_dto(schema.stats),
    )


def from_ingestion_create(dto: IngestionCreate) -> Ingestion:
    """Convert IngestionCreate DTO to Ingestion schema."""
    return Ingestion(
        filename=dto.filename,
        content_type=dto.content_type,
        format=dto.format,
        status="stored_raw",
        stats=IngestionStatsSchema(),
    )


def to_raw_measurement_dto(schema: RawMeasurement) -> RawMeasurementOut:
    """Convert RawMeasurement schema to RawMeasurementOut DTO."""
    return RawMeasurementOut(
        id=schema._id,
        ingestion_id=schema.ingestion_id,
        subject_id=schema.subject_id,
        timestamp=schema.timestamp,
        signal_name=schema.signal_name,
        value=schema.value,
    )


def from_raw_measurement_create(dto: RawMeasurementCreate) -> RawMeasurement:
    """Convert RawMeasurementCreate DTO to RawMeasurement schema."""
    return RawMeasurement(
        ingestion_id=dto.ingestion_id,
        subject_id=dto.subject_id,
        timestamp=dto.timestamp,
        signal_name=dto.signal_name,
        value=dto.value,
    )
