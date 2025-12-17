"""Service layer for ingestion business logic and data access."""
import csv
import io
from datetime import datetime
from typing import Optional
from app.database import get_database
from app.modules.ingestion.schemas import Ingestion, IngestionStats, RawMeasurement
from app.modules.ingestion.dtos import UploadResponse, IngestionCreate, RawMeasurementCreate
from app.modules.ingestion.mappers import from_ingestion_create, from_raw_measurement_create
from app.common.types import PyObjectId


class IngestionService:
    """Service for handling ingestion business logic and data access."""
    
    SUPPORTED_TIMESTAMP_FORMATS = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
    ]
    
    BATCH_SIZE = 1000
    
    async def upload_file(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        format: str
    ) -> UploadResponse:
        db = get_database()
        
        ingestion_create_dto = IngestionCreate(
            filename=filename,
            content_type=content_type,
            format=format
        )
        ingestion_schema = from_ingestion_create(ingestion_create_dto)
        
        ingestion_dict = ingestion_schema.model_dump(by_alias=True, exclude_none=True)
        insert_result = await db.ingestions.insert_one(ingestion_dict)
        ingestion_id = insert_result.inserted_id
        
        rows_read, rows_inserted, rows_failed = await self._process_file_by_format(
            file_content, ingestion_id, format, db
        )
        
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
    
    async def _process_file_by_format(
        self,
        file_content: bytes,
        ingestion_id: PyObjectId,
        format: str,
        db
    ) -> tuple[int, int, int]:
        is_long_format = format == "long"
        
        if is_long_format:
            return await self._process_long_format(file_content, ingestion_id, db)
        
        raise ValueError(f"Unsupported format: {format}")
    
    async def _process_long_format(
        self,
        file_content: bytes,
        ingestion_id: PyObjectId,
        db
    ) -> tuple[int, int, int]:
        rows_read = 0
        rows_inserted = 0
        rows_failed = 0
        
        file_text = file_content.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(file_text))
        
        measurement_batch = []
        
        for csv_row in csv_reader:
            rows_read += 1
            
            measurement_dto = self._parse_csv_row_to_measurement(csv_row, ingestion_id)
            print(measurement_dto)
            if measurement_dto is None:
                rows_failed += 1
                continue
            
            measurement_dict = self._convert_measurement_to_dict(measurement_dto)
            measurement_batch.append(measurement_dict)
            
            is_batch_full = len(measurement_batch) >= self.BATCH_SIZE
            if is_batch_full:
                batch_inserted, batch_failed = await self._insert_batch(measurement_batch, db)
                rows_inserted += batch_inserted
                rows_failed += batch_failed
                measurement_batch = []
        
        if measurement_batch:
            batch_inserted, batch_failed = await self._insert_batch(measurement_batch, db)
            rows_inserted += batch_inserted
            rows_failed += batch_failed
        
        return rows_read, rows_inserted, rows_failed
    
    def _parse_csv_row_to_measurement(
        self,
        csv_row: dict[str, str],
        ingestion_id: PyObjectId
    ) -> Optional[RawMeasurementCreate]:
        subject_id = csv_row.get("subject_id", "").strip()
        timestamp_str = csv_row.get("timestamp", "").strip()
        signal_name = csv_row.get("signal_name", "").strip()
        value_str = csv_row.get("value", "").strip()
        
        has_all_required_fields = all([subject_id, timestamp_str, signal_name, value_str])
        if not has_all_required_fields:
            return None
        
        timestamp = self._parse_timestamp(timestamp_str)
        if timestamp is None:
            return None
        
        measurement_value = self._parse_measurement_value(value_str)
        if measurement_value is None:
            return None
        
        return RawMeasurementCreate(
            ingestion_id=PyObjectId(ingestion_id),
            subject_id=subject_id,
            timestamp=timestamp,
            signal_name=signal_name,
            value=measurement_value
        )
    
    def _parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        try:
            normalized_timestamp = timestamp_str.replace('Z', '+00:00')
            return datetime.fromisoformat(normalized_timestamp)
        except ValueError:
            pass
        
        for timestamp_format in self.SUPPORTED_TIMESTAMP_FORMATS:
            try:
                return datetime.strptime(timestamp_str, timestamp_format)
            except ValueError:
                continue
        
        return None
    
    def _parse_measurement_value(self, value_str: str) -> Optional[float]:
        try:
            return float(value_str)
        except ValueError:
            return None
    
    def _convert_measurement_to_dict(self, measurement_dto: RawMeasurementCreate) -> dict:
        measurement_schema = from_raw_measurement_create(measurement_dto)
        measurement_dict = measurement_schema.model_dump(by_alias=True, exclude_none=True)
        
        from bson import ObjectId
        if "ingestion_id" in measurement_dict:
            measurement_dict["ingestion_id"] = ObjectId(str(measurement_dict["ingestion_id"]))
        
        return measurement_dict
    
    async def _insert_batch(
        self,
        measurement_batch: list[dict],
        db
    ) -> tuple[int, int]:
        try:
            await db.raw_measurements.insert_many(measurement_batch, ordered=False)
            rows_inserted = len(measurement_batch)
            rows_failed = 0
            return rows_inserted, rows_failed
        except Exception:
            return await self._insert_measurements_individually(measurement_batch, db)
    
    async def _insert_measurements_individually(
        self,
        measurement_batch: list[dict],
        db
    ) -> tuple[int, int]:
        rows_inserted = 0
        rows_failed = 0
        
        for measurement_dict in measurement_batch:
            try:
                await db.raw_measurements.insert_one(measurement_dict)
                rows_inserted += 1
            except Exception:
                rows_failed += 1
        
        return rows_inserted, rows_failed


_ingestion_service = IngestionService()


async def upload_file(
    file_content: bytes,
    filename: str,
    content_type: str,
    format: str
) -> UploadResponse:
    return await _ingestion_service.upload_file(file_content, filename, content_type, format)
