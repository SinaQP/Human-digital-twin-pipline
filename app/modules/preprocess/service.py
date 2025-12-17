"""Service layer for preprocess business logic and data access."""
from datetime import datetime, timedelta
from typing import List, Dict, Set, Optional
from statistics import mean, stdev
from bson import ObjectId
from app.database import get_database
from app.modules.preprocess.schemas import (
    PreprocessJob,
    PreprocessJobConfig,
    PreprocessJobStats,
    ProcessedWindow,
)
from app.modules.preprocess.dtos import PreprocessRunRequest, PreprocessJobOut
from app.modules.preprocess.mappers import to_preprocess_job_dto
from app.modules.preprocess.constants import (
    DEFAULT_TARGET_SIGNAL,
    DEFAULT_AGGREGATIONS,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    SUPPORTED_AGGREGATIONS,
)
from app.common.types import PyObjectId


class PreprocessService:
    """Service for handling preprocessing business logic and data access."""
    
    def _to_object_id(self, value: PyObjectId) -> ObjectId:
        """Convert PyObjectId to ObjectId for MongoDB queries."""
        return ObjectId(str(value))
    
    async def create_and_run_job(self, request: PreprocessRunRequest) -> tuple[PyObjectId, str]:
        """Create a preprocessing job and return job_id and status."""
        db = get_database()
        
        config_schema = PreprocessJobConfig(
            window_size_sec=request.window_size_sec,
            step_sec=request.step_sec,
            target_signal=DEFAULT_TARGET_SIGNAL,
            aggregations=request.aggregations,
        )
        
        job_schema = PreprocessJob(
            ingestion_id=request.ingestion_id,
            status=JOB_STATUS_QUEUED,
            config=config_schema,
            stats=PreprocessJobStats(),
        )
        
        job_dict = job_schema.model_dump(by_alias=True, exclude_none=True)
        job_dict["ingestion_id"] = self._to_object_id(request.ingestion_id)
        insert_result = await db.preprocess_jobs.insert_one(job_dict)
        job_id = insert_result.inserted_id
        
        return PyObjectId(job_id), JOB_STATUS_QUEUED
    
    async def get_job(self, job_id: PyObjectId) -> PreprocessJobOut:
        """Get a preprocessing job by ID."""
        db = get_database()
        object_id = self._to_object_id(job_id)
        job_doc = await db.preprocess_jobs.find_one({"_id": object_id})
        
        if job_doc is None:
            raise ValueError(f"Job not found: {job_id}")
        
        job_schema = PreprocessJob(**job_doc)
        return to_preprocess_job_dto(job_schema)
    
    async def get_processed_count(self, ingestion_id: PyObjectId) -> int:
        """Get count of processed windows for an ingestion."""
        db = get_database()
        object_id = self._to_object_id(ingestion_id)
        count = await db.processed_windows.count_documents({"ingestion_id": object_id})
        return count
    
    async def run_preprocessing(
        self,
        job_id: PyObjectId,
        ingestion_id: PyObjectId,
        window_size_sec: int,
        step_sec: int,
        aggregations: List[str],
        target_signal: str = DEFAULT_TARGET_SIGNAL,
    ) -> None:
        """Run preprocessing for a job."""
        db = get_database()
        
        try:
            await self._update_job_status(db, job_id, JOB_STATUS_RUNNING)
            
            subject_ids = await self._get_subject_ids(ingestion_id, db)
            stats = PreprocessJobStats(
                subjects=len(subject_ids),
                windows_written=0,
                rows_read=0,
                feature_keys=[],
            )
            
            all_feature_keys: Set[str] = set()
            
            for subject_id in subject_ids:
                min_ts, max_ts = await self._get_time_range(ingestion_id, subject_id, db)
                
                has_valid_time_range = min_ts is not None and max_ts is not None
                if not has_valid_time_range:
                    continue
                
                windows = self._generate_windows(min_ts, max_ts, window_size_sec, step_sec)
                window_docs = []
                
                for window_start, window_end in windows:
                    window_data = await self._get_window_data(
                        ingestion_id, subject_id, window_start, window_end, db
                    )
                    
                    has_window_data = bool(window_data)
                    if not has_window_data:
                        continue
                    
                    stats.rows_read += len(window_data)
                    
                    signal_groups = self._group_by_signal(window_data)
                    features = self._calculate_features(signal_groups, aggregations)
                    target = await self._calculate_target(
                        ingestion_id, subject_id, window_end, target_signal, db
                    )
                    
                    all_feature_keys.update(features.keys())
                    
                    window_doc = ProcessedWindow(
                        ingestion_id=ingestion_id,
                        subject_id=subject_id,
                        window_start=window_start,
                        window_end=window_end,
                        features=features,
                        target=target,
                    )
                    window_dict = window_doc.model_dump(by_alias=True, exclude_none=True)
                    window_dict["ingestion_id"] = self._to_object_id(ingestion_id)
                    window_docs.append(window_dict)
                
                has_windows_to_insert = bool(window_docs)
                if has_windows_to_insert:
                    await db.processed_windows.insert_many(window_docs, ordered=False)
                    stats.windows_written += len(window_docs)
            
            stats.feature_keys = sorted(list(all_feature_keys))
            
            object_id = self._to_object_id(job_id)
            await db.preprocess_jobs.update_one(
                {"_id": object_id},
                {
                    "$set": {
                        "status": JOB_STATUS_DONE,
                        "stats": stats.model_dump(),
                    }
                }
            )
            
        except Exception as e:
            await self._update_job_status(db, job_id, JOB_STATUS_FAILED, str(e))
            raise
    
    async def _update_job_status(
        self, db, job_id: PyObjectId, status: str, error: Optional[str] = None
    ) -> None:
        """Update job status in database."""
        object_id = self._to_object_id(job_id)
        update_data = {"status": status}
        if error is not None:
            update_data["error"] = error
        
        await db.preprocess_jobs.update_one(
            {"_id": object_id},
            {"$set": update_data}
        )
    
    async def _get_subject_ids(self, ingestion_id: PyObjectId, db) -> List[str]:
        """Get all unique subject_ids for an ingestion."""
        object_id = self._to_object_id(ingestion_id)        
        subject_ids = await db.raw_measurements.distinct("subject_id", {"ingestion_id": object_id})
        return subject_ids
    
    async def _get_time_range(
        self, ingestion_id: PyObjectId, subject_id: str, db
    ) -> tuple[Optional[datetime], Optional[datetime]]:
        """Get min and max timestamp for a subject."""
        object_id = self._to_object_id(ingestion_id)
        pipeline = [
            {"$match": {"ingestion_id": object_id, "subject_id": subject_id}},
            {
                "$group": {
                    "_id": None,
                    "min_ts": {"$min": "$timestamp"},
                    "max_ts": {"$max": "$timestamp"},
                }
            },
        ]
        
        cursor = db.raw_measurements.aggregate(pipeline)
        result = await cursor.to_list(length=1)
        
        if not result:
            return None, None
        
        return result[0]["min_ts"], result[0]["max_ts"]
    
    def _generate_windows(
        self, min_ts: datetime, max_ts: datetime, window_size_sec: int, step_sec: int
    ) -> List[tuple[datetime, datetime]]:
        """Generate windows for a time range."""
        windows = []
        window_start = min_ts
        
        while window_start < max_ts:
            window_end = window_start + timedelta(seconds=window_size_sec)
            if window_end > max_ts:
                window_end = max_ts
            
            windows.append((window_start, window_end))
            window_start += timedelta(seconds=step_sec)
        
        return windows
    
    async def _get_window_data(
        self,
        ingestion_id: PyObjectId,
        subject_id: str,
        window_start: datetime,
        window_end: datetime,
        db,
    ) -> List[Dict]:
        """Get raw measurement data for a window."""
        object_id = self._to_object_id(ingestion_id)
        cursor = db.raw_measurements.find(
            {
                "ingestion_id": object_id,
                "subject_id": subject_id,
                "timestamp": {"$gte": window_start, "$lt": window_end},
            }
        )
        data = await cursor.to_list(length=None)
        return data
    
    def _group_by_signal(self, window_data: List[Dict]) -> Dict[str, List[float]]:
        """Group window data by signal_name."""
        groups: Dict[str, List[float]] = {}
        for row in window_data:
            signal_name = row["signal_name"]
            value = row["value"]
            if signal_name not in groups:
                groups[signal_name] = []
            groups[signal_name].append(value)
        return groups
    
    def _calculate_features(
        self, signal_groups: Dict[str, List[float]], aggregations: List[str]
    ) -> Dict[str, float]:
        """Calculate features for signal groups."""
        features: Dict[str, float] = {}
        
        for signal_name, values in signal_groups.items():
            has_values = bool(values)
            if not has_values:
                continue
            
            for agg in aggregations:
                key = f"{signal_name}_{agg}"
                try:
                    feature_value = self._apply_aggregation(agg, values)
                    if feature_value is not None:
                        features[key] = feature_value
                except Exception:
                    continue
        
        return features
    
    def _apply_aggregation(self, aggregation: str, values: List[float]) -> Optional[float]:
        """Apply a single aggregation function to values."""
        has_multiple_values = len(values) > 1
        
        if aggregation == "mean":
            return mean(values)
        elif aggregation == "std":
            return stdev(values) if has_multiple_values else 0.0
        elif aggregation == "min":
            return min(values)
        elif aggregation == "max":
            return max(values)
        elif aggregation == "last":
            return values[-1]
        
        return None
    
    async def _calculate_target(
        self,
        ingestion_id: PyObjectId,
        subject_id: str,
        window_end: datetime,
        target_signal: str,
        db,
    ) -> Dict[str, float]:
        """Calculate target values (next values after window_end for target signal)."""
        target: Dict[str, float] = {}
        
        object_id = self._to_object_id(ingestion_id)
        next_measurement = await db.raw_measurements.find_one(
            {
                "ingestion_id": object_id,
                "subject_id": subject_id,
                "signal_name": target_signal,
                "timestamp": {"$gte": window_end},
            },
            sort=[("timestamp", 1)],
        )
        
        if next_measurement:
            value = next_measurement["value"]
            target[f"{target_signal}_next"] = value
        
        return target


_preprocess_service = PreprocessService()


def get_preprocess_service() -> PreprocessService:
    """Get the preprocess service instance."""
    return _preprocess_service
