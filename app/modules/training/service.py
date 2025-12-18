"""Service layer for training business logic and data access."""
from typing import Optional
from bson import ObjectId
from app.database import get_database
from app.modules.training.schemas import TrainingJob, Model, TrainingJobConfig, TrainingJobStats, TrainingJobMetrics
from app.modules.training.dtos import (
    TrainingJobCreate, 
    TrainingJobOut, 
    ModelCreate, 
    ModelOut,
    TrainRunRequest,
    TrainRunResponse
)
from app.modules.training.mappers import (
    from_training_job_create,
    to_training_job_out,
    from_model_create,
    to_model_out,
    from_train_run_request
)
from app.modules.training.constants import JOB_STATUS_QUEUED, JOB_STATUS_DONE, JOB_STATUS_FAILED
from app.common.types import PyObjectId


class TrainingService:
    """Service for handling training business logic and data access."""
    
    def _to_object_id(self, value: PyObjectId) -> ObjectId:
        return ObjectId(str(value))
    
    async def create_and_run_job(self, request: TrainRunRequest) -> TrainRunResponse:
        """
        Create a training job after validating preprocess job.
        
        Args:
            request: Training run request DTO
            
        Returns:
            Training job creation response with job_id and status
            
        Raises:
            ValueError: If preprocess job not found or status is not 'done'
        """
        db = get_database()
        
        preprocess_job_object_id = self._to_object_id(request.preprocess_job_id)
        preprocess_job_doc = await db.preprocess_jobs.find_one({"_id": preprocess_job_object_id})
        
        if preprocess_job_doc is None:
            raise ValueError(f"Preprocess job not found: {request.preprocess_job_id}")
        
        preprocess_status = preprocess_job_doc.get("status")
        is_preprocess_done = preprocess_status == JOB_STATUS_DONE
        if not is_preprocess_done:
            raise ValueError(
                f"Preprocess job status must be 'done', but got '{preprocess_status}'"
            )
        
        preprocess_stats = preprocess_job_doc.get("stats", {})
        feature_keys = preprocess_stats.get("feature_keys", [])
        has_feature_keys = bool(feature_keys)
        if not has_feature_keys:
            failed_config = TrainingJobConfig(
                model_type=request.model_type,
                target_key=request.target_key,
                train_ratio=request.train_ratio
            )
            failed_training_job_schema = TrainingJob(
                ingestion_id=request.ingestion_id,
                preprocess_job_id=request.preprocess_job_id,
                status=JOB_STATUS_FAILED,
                config=failed_config,
                stats=TrainingJobStats(),
                metrics=TrainingJobMetrics(),
                error="Preprocess job has no feature_keys; dataset cannot be built"
            )
            training_job_dict = self._prepare_training_job_dict(
                failed_training_job_schema, request.ingestion_id, preprocess_job_object_id
            )
            training_job_id = await self._insert_training_job(db, training_job_dict)
            raise ValueError("Preprocess job has no feature_keys; dataset cannot be built")
        
        training_job_schema = from_train_run_request(request)
        training_job_dict = self._prepare_training_job_dict(
            training_job_schema, request.ingestion_id, preprocess_job_object_id
        )
        
        training_job_id = await self._insert_training_job(db, training_job_dict)
        
        return TrainRunResponse(
            training_job_id=PyObjectId(training_job_id),
            status=JOB_STATUS_QUEUED
        )
    
    def _prepare_training_job_dict(
        self, training_job_schema: TrainingJob, ingestion_id: PyObjectId, preprocess_job_object_id: ObjectId
    ) -> dict:
        training_job_dict = training_job_schema.model_dump(by_alias=True, exclude_none=True)
        training_job_dict["ingestion_id"] = self._to_object_id(ingestion_id)
        training_job_dict["preprocess_job_id"] = preprocess_job_object_id
        return training_job_dict
    
    async def _insert_training_job(self, db, training_job_dict: dict) -> ObjectId:
        insert_result = await db.training_jobs.insert_one(training_job_dict)
        return insert_result.inserted_id
    
    async def create_training_job(self, dto: TrainingJobCreate) -> TrainingJobOut:
        """
        Create a new training job.
        
        Args:
            dto: Training job creation DTO
            
        Returns:
            Created training job DTO
        """
        db = get_database()
        
        training_job_schema = from_training_job_create(dto)
        training_job_dict = training_job_schema.model_dump(by_alias=True, exclude_none=True)
        training_job_id = await self._insert_training_job(db, training_job_dict)
        training_job_schema.id = training_job_id
        
        return to_training_job_out(training_job_schema)
    
    async def get_training_job(self, job_id: PyObjectId) -> TrainingJobOut:
        """
        Get a training job by ID.
        
        Args:
            job_id: Training job ID
            
        Returns:
            Training job DTO
            
        Raises:
            ValueError: If training job not found
        """
        db = get_database()
        job_object_id = self._to_object_id(job_id)
        job_dict = await db.training_jobs.find_one({"_id": job_object_id})
        
        if job_dict is None:
            raise ValueError(f"Training job not found: {job_id}")
        
        training_job_schema = TrainingJob(**job_dict)
        return to_training_job_out(training_job_schema)
    
    async def create_model(self, dto: ModelCreate) -> ModelOut:
        """
        Create a new model.
        
        Args:
            dto: Model creation DTO
            
        Returns:
            Created model DTO
        """
        db = get_database()
        
        model_schema = from_model_create(dto)
        model_dict = model_schema.model_dump(by_alias=True, exclude_none=True)
        model_id = await self._insert_model(db, model_dict)
        model_schema.id = model_id
        
        return to_model_out(model_schema)
    
    async def _insert_model(self, db, model_dict: dict) -> ObjectId:
        insert_result = await db.models.insert_one(model_dict)
        return insert_result.inserted_id
    
    async def get_model(self, model_id: PyObjectId) -> Optional[ModelOut]:
        """
        Get a model by ID.
        
        Args:
            model_id: Model ID
            
        Returns:
            Model DTO if found, None otherwise
        """
        db = get_database()
        model_dict = await db.models.find_one({"_id": model_id})
        
        if model_dict is None:
            return None
        
        model_schema = Model(**model_dict)
        return to_model_out(model_schema)


def get_training_service() -> TrainingService:
    return TrainingService()
