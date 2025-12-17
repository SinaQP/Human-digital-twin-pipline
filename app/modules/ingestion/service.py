"""Service layer for ingestion business logic and data access."""
import csv
import io
from datetime import datetime
from app.database import get_database
from app.modules.ingestion.schemas import Ingestion, IngestionStats, RawMeasurement
from app.modules.ingestion.dtos import UploadResponse, IngestionCreate, RawMeasurementCreate
from app.modules.ingestion.mappers import from_ingestion_create, from_raw_measurement_create
from app.common.types import PyObjectId


async def upload_file(
    file_content: bytes,
    filename: str,
    content_type: str,
    format: str
) -> UploadResponse:
    """
    Process uploaded file and create ingestion record with raw measurements.
    
    Args:
        file_content: File content as bytes
        filename: Name of the uploaded file
        content_type: MIME type of the file
        format: Data format ('long' or 'wide')
    
    Returns:
        UploadResponse with ingestion_id and statistics
    """
    db = get_database()
    
    # Create ingestion record
    ingestion_create_dto = IngestionCreate(
        filename=filename,
        content_type=content_type,
        format=format
    )
    ingestion_create = from_ingestion_create(ingestion_create_dto)
    
    # Insert ingestion record
    ingestion_dict = ingestion_create.model_dump(by_alias=True, exclude_none=True)
    result = await db.ingestions.insert_one(ingestion_dict)
    ingestion_id = result.inserted_id
    
    # Initialize statistics
    rows_read = 0
    rows_inserted = 0
    rows_failed = 0
    
    # Process file based on format
    if format == "long":
        rows_read, rows_inserted, rows_failed = await _process_long_format(
            file_content, ingestion_id, db
        )
    else:
        # For now, only "long" format is supported
        raise ValueError(f"Unsupported format: {format}")
    
    # Update ingestion record with statistics
    stats = IngestionStats(
        rows_read=rows_read,
        rows_inserted=rows_inserted,
        rows_failed=rows_failed
    )
    await db.ingestions.update_one(
        {"_id": ingestion_id},
        {"$set": {"stats": stats.model_dump()}}
    )
    
    return UploadResponse(
        ingestion_id=PyObjectId(ingestion_id),
        rows_read=rows_read,
        rows_inserted=rows_inserted,
        rows_failed=rows_failed
    )


async def _process_long_format(
    file_content: bytes,
    ingestion_id: PyObjectId,
    db
) -> tuple[int, int, int]:
    """
    Process file in long format (CSV with columns: subject_id, timestamp, signal_name, value).
    
    Args:
        file_content: File content as bytes
        ingestion_id: ID of the ingestion record
        db: Database instance
    
    Returns:
        Tuple of (rows_read, rows_inserted, rows_failed)
    """
    rows_read = 0
    rows_inserted = 0
    rows_failed = 0
    
    file_text = file_content.decode('utf-8')
    
    csv_reader = csv.DictReader(io.StringIO(file_text))
    
    batch = []
    batch_size = 1000
    
    for row in csv_reader:
        rows_read += 1
        
        try:
            subject_id = row.get("subject_id", "").strip()
            timestamp_str = row.get("timestamp", "").strip()
            signal_name = row.get("signal_name", "").strip()
            value_str = row.get("value", "").strip()
            
            if not all([subject_id, timestamp_str, signal_name, value_str]):
                rows_failed += 1
                continue
            
            try:
                timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            except ValueError:
                try:
                    for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"]:
                        try:
                            timestamp = datetime.strptime(timestamp_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        raise ValueError(f"Unable to parse timestamp: {timestamp_str}")
                except Exception:
                    rows_failed += 1
                    continue
            
            try:
                value = float(value_str)
            except ValueError:
                rows_failed += 1
                continue
            
            # Create raw measurement
            raw_measurement_create_dto = RawMeasurementCreate(
                ingestion_id=PyObjectId(ingestion_id),
                subject_id=subject_id,
                timestamp=timestamp,
                signal_name=signal_name,
                value=value
            )
            raw_measurement_create = from_raw_measurement_create(raw_measurement_create_dto)
            
            batch.append(raw_measurement_create.model_dump(by_alias=True, exclude_none=True))
            
            # Insert batch when it reaches batch_size
            if len(batch) >= batch_size:
                try:
                    await db.raw_measurements.insert_many(batch, ordered=False)
                    rows_inserted += len(batch)
                except Exception:
                    # If batch insert fails, try individual inserts
                    for item in batch:
                        try:
                            await db.raw_measurements.insert_one(item)
                            rows_inserted += 1
                        except Exception:
                            rows_failed += 1
                batch = []
        
        except Exception:
            rows_failed += 1
            continue
    
    # Insert remaining batch
    if batch:
        try:
            await db.raw_measurements.insert_many(batch, ordered=False)
            rows_inserted += len(batch)
        except Exception:
            # If batch insert fails, try individual inserts
            for item in batch:
                try:
                    await db.raw_measurements.insert_one(item)
                    rows_inserted += 1
                except Exception:
                    rows_failed += 1
    
    return rows_read, rows_inserted, rows_failed
