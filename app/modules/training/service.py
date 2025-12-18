"""Service layer for training business logic and data access."""
import os
import math
from typing import Optional, List, Dict, Tuple
from datetime import datetime
from bson import ObjectId
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
import joblib
from app.database import get_database
from app.modules.training.schemas import TrainingJob, Model, TrainingJobConfig, TrainingJobStats, TrainingJobMetrics, ModelMetrics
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
from app.modules.training.constants import JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_PREPARED, JOB_STATUS_DONE, JOB_STATUS_FAILED
from app.modules.preprocess.schemas import ProcessedWindow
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
        model_object_id = self._to_object_id(model_id)
        model_dict = await db.models.find_one({"_id": model_object_id})
        
        if model_dict is None:
            return None
        
        model_schema = Model(**model_dict)
        return to_model_out(model_schema)
    
    async def _load_valid_windows(
        self, ingestion_id: PyObjectId, target_key: str
    ) -> List[Dict]:
        """
        Load valid processed windows for training.
        
        Args:
            ingestion_id: Ingestion ID to filter windows
            target_key: Target key to extract from target dict (e.g., "HR_next")
            
        Returns:
            List of window dictionaries with subject_id, window_start, features, y_value
        """
        db = get_database()
        ingestion_object_id = self._to_object_id(ingestion_id)
        
        cursor = db.processed_windows.find({"ingestion_id": ingestion_object_id})
        valid_windows = []
        
        async for window_doc in cursor:
            features = window_doc.get("features", {})
            target = window_doc.get("target", {})
            y_value = target.get(target_key)
            
            has_features = bool(features)
            has_valid_y = y_value is not None and isinstance(y_value, (int, float))
            
            if has_features and has_valid_y:
                valid_windows.append({
                    "subject_id": window_doc.get("subject_id"),
                    "window_start": window_doc.get("window_start"),
                    "features": features,
                    "y_value": y_value
                })
        
        return valid_windows
    
    def _build_X_and_y(
        self, windows: List[Dict], feature_keys: List[str]
    ) -> Tuple[List[List[float]], List[float]]:
        """
        Build X matrix and y vector from valid windows.
        
        Args:
            windows: List of valid window dictionaries
            feature_keys: Ordered list of feature keys for columns
            
        Returns:
            Tuple of (X matrix, y vector)
        """
        X = []
        y = []
        
        for window in windows:
            features = window["features"]
            row = [features.get(key, 0.0) for key in feature_keys]
            X.append(row)
            y.append(window["y_value"])
        
        return X, y
    
    async def prepare_dataset(self, job_id: PyObjectId) -> Tuple[int, int]:
        """
        Prepare dataset for training by loading windows, building X/y, and splitting.
        
        Args:
            job_id: Training job ID
            
        Returns:
            Tuple of (train_rows, test_rows)
            
        Raises:
            ValueError: If training job or preprocess job not found
        """
        db = get_database()
        job_object_id = self._to_object_id(job_id)
        job_dict = await db.training_jobs.find_one({"_id": job_object_id})
        
        if job_dict is None:
            raise ValueError(f"Training job not found: {job_id}")
        
        await self._update_training_job_status(db, job_object_id, JOB_STATUS_RUNNING)
        
        training_job = TrainingJob(**job_dict)
        ingestion_id = training_job.ingestion_id
        target_key = training_job.config.target_key
        train_ratio = training_job.config.train_ratio
        
        preprocess_job_object_id = self._to_object_id(training_job.preprocess_job_id)
        preprocess_job_doc = await db.preprocess_jobs.find_one({"_id": preprocess_job_object_id})
        
        if preprocess_job_doc is None:
            await self._update_training_job_status(db, job_object_id, JOB_STATUS_FAILED, f"Preprocess job not found: {training_job.preprocess_job_id}")
            raise ValueError(f"Preprocess job not found: {training_job.preprocess_job_id}")
        
        preprocess_stats = preprocess_job_doc.get("stats", {})
        feature_keys = preprocess_stats.get("feature_keys", [])
        
        # TODO: For robustness, filter processed_windows by both ingestion_id and preprocess_job_id
        # Currently filtering only by ingestion_id assumes one preprocess job per ingestion
        valid_windows = await self._load_valid_windows(ingestion_id, target_key)
        train_windows, test_windows = self._split_windows_per_subject(valid_windows, train_ratio)
        
        train_rows = len(train_windows)
        test_rows = len(test_windows)
        
        if train_rows == 0 or test_rows == 0:
            await self._update_training_job_status(db, job_object_id, JOB_STATUS_FAILED, "not enough data after split")
        else:
            X_train, y_train = self._build_X_and_y(train_windows, feature_keys)
            X_test, y_test = self._build_X_and_y(test_windows, feature_keys)
            await self._update_training_job_stats(db, job_object_id, train_rows, test_rows)
            await self._update_training_job_status(db, job_object_id, JOB_STATUS_PREPARED)
        
        return train_rows, test_rows
    
    def _split_windows_per_subject(
        self, windows: List[Dict], train_ratio: float
    ) -> Tuple[List[Dict], List[Dict]]:
        """
        Split windows into train and test sets per subject (time-based).
        
        Args:
            windows: List of valid windows
            train_ratio: Ratio of training data (0.0-1.0)
            
        Returns:
            Tuple of (train_windows, test_windows)
        """
        from collections import defaultdict
        
        subject_groups = defaultdict(list)
        for window in windows:
            subject_id = window["subject_id"]
            subject_groups[subject_id].append(window)
        
        train_windows = []
        test_windows = []
        
        for subject_id, subject_windows in subject_groups.items():
            subject_windows.sort(key=lambda w: w["window_start"])
            subject_train, subject_test = self._split_subject_windows(
                subject_windows, train_ratio
            )
            train_windows.extend(subject_train)
            test_windows.extend(subject_test)
        
        return train_windows, test_windows
    
    def _split_subject_windows(
        self, windows: List[Dict], train_ratio: float
    ) -> Tuple[List[Dict], List[Dict]]:
        """
        Split windows for a single subject using time-based split.
        
        Args:
            windows: List of windows for one subject (already sorted by window_start)
            train_ratio: Ratio of training data (0.0-1.0)
            
        Returns:
            Tuple of (train_windows, test_windows)
        """
        import math
        
        total_count = len(windows)
        split_index = math.floor(total_count * train_ratio)
        
        train_windows = windows[:split_index]
        test_windows = windows[split_index:]
        
        return train_windows, test_windows
    
    async def _update_training_job_stats(
        self, db, job_object_id: ObjectId, train_rows: int, test_rows: int
    ) -> None:
        """
        Update training job stats with train_rows and test_rows.
        
        Args:
            db: Database instance
            job_object_id: Training job ObjectId
            train_rows: Number of training rows
            test_rows: Number of test rows
        """
        stats = TrainingJobStats(train_rows=train_rows, test_rows=test_rows)
        await db.training_jobs.update_one(
            {"_id": job_object_id},
            {"$set": {"stats": stats.model_dump()}}
        )
    
    async def _update_training_job_status(
        self, db, job_object_id: ObjectId, status: str, error: Optional[str] = None
    ) -> None:
        """
        Update training job status and error message.
        
        Args:
            db: Database instance
            job_object_id: Training job ObjectId
            status: Job status
            error: Error message if any
        """
        update_data = {"status": status}
        if error is not None:
            update_data["error"] = error
        
        await db.training_jobs.update_one(
            {"_id": job_object_id},
            {"$set": update_data}
        )
    
    async def train_model(self, job_id: PyObjectId) -> PyObjectId:
        """
        Train a model for the given training job.
        
        Args:
            job_id: Training job ID
            
        Returns:
            Model ID of the trained model
            
        Raises:
            ValueError: If training job status is not 'prepared' or other validation errors
        """
        db = get_database()
        job_object_id = self._to_object_id(job_id)
        job_dict = await db.training_jobs.find_one({"_id": job_object_id})
        
        if job_dict is None:
            raise ValueError(f"Training job not found: {job_id}")
        
        training_job = TrainingJob(**job_dict)
        is_prepared = training_job.status == JOB_STATUS_PREPARED
        if not is_prepared:
            raise ValueError(f"Training job status must be 'prepared', but got '{training_job.status}'")
        
        await self._update_training_job_status(db, job_object_id, JOB_STATUS_RUNNING)
        
        try:
            ingestion_id = training_job.ingestion_id
            target_key = training_job.config.target_key
            train_ratio = training_job.config.train_ratio
            model_type = training_job.config.model_type
            
            preprocess_job_object_id = self._to_object_id(training_job.preprocess_job_id)
            preprocess_job_doc = await db.preprocess_jobs.find_one({"_id": preprocess_job_object_id})
            
            if preprocess_job_doc is None:
                raise ValueError(f"Preprocess job not found: {training_job.preprocess_job_id}")
            
            preprocess_stats = preprocess_job_doc.get("stats", {})
            feature_keys = preprocess_stats.get("feature_keys", [])
            
            valid_windows = await self._load_valid_windows(ingestion_id, target_key)
            train_windows, test_windows = self._split_windows_per_subject(valid_windows, train_ratio)
            
            X_train, y_train = self._build_X_and_y(train_windows, feature_keys)
            X_test, y_test = self._build_X_and_y(test_windows, feature_keys)
            
            model = self._train_ridge_model(X_train, y_train)
            
            y_pred = model.predict(X_test)
            mae = mean_absolute_error(y_test, y_pred)
            rmse = math.sqrt(mean_squared_error(y_test, y_pred))
            
            model_id = ObjectId()
            artifact_path = self._save_model_artifact(model, model_id)
            
            model_schema = Model(
                id=model_id,
                ingestion_id=ingestion_id,
                preprocess_job_id=training_job.preprocess_job_id,
                model_type=model_type,
                feature_keys=feature_keys,
                target_key=target_key,
                metrics=ModelMetrics(mae=mae, rmse=rmse),
                artifact_path=artifact_path
            )
            
            model_dict = model_schema.model_dump(by_alias=True, exclude_none=True)
            model_dict["_id"] = model_id
            model_dict["ingestion_id"] = self._to_object_id(ingestion_id)
            model_dict["preprocess_job_id"] = preprocess_job_object_id
            await db.models.insert_one(model_dict)
            
            await self._update_training_job_after_training(
                db, job_object_id, PyObjectId(model_id), mae, rmse
            )
            
            return PyObjectId(model_id)
            
        except Exception as e:
            await self._update_training_job_status(db, job_object_id, JOB_STATUS_FAILED, str(e))
            raise
    
    def _train_ridge_model(self, X_train: List[List[float]], y_train: List[float]) -> Ridge:
        """
        Train a Ridge regression model.
        
        Args:
            X_train: Training features matrix
            y_train: Training target vector
            
        Returns:
            Trained Ridge model
        """
        alpha = 1.0
        model = Ridge(alpha=alpha)
        model.fit(X_train, y_train)
        return model
    
    def _save_model_artifact(self, model: Ridge, model_id: ObjectId) -> str:
        """
        Save model as artifact file.
        
        Args:
            model: Trained model
            model_id: Model ID for filename
            
        Returns:
            Artifact file path
        """
        artifacts_dir = "artifacts/models"
        os.makedirs(artifacts_dir, exist_ok=True)
        
        artifact_path = os.path.join(artifacts_dir, f"{model_id}.joblib")
        joblib.dump(model, artifact_path)
        
        return artifact_path
    
    async def _update_training_job_after_training(
        self, db, job_object_id: ObjectId, model_id: PyObjectId, mae: float, rmse: float
    ) -> None:
        """
        Update training job after successful training.
        
        Args:
            db: Database instance
            job_object_id: Training job ObjectId
            model_id: Trained model ID
            mae: Mean Absolute Error
            rmse: Root Mean Squared Error
        """
        metrics = TrainingJobMetrics(mae=mae, rmse=rmse)
        await db.training_jobs.update_one(
            {"_id": job_object_id},
            {
                "$set": {
                    "status": JOB_STATUS_DONE,
                    "metrics": metrics.model_dump(),
                    "model_id": self._to_object_id(model_id)
                }
            }
        )
    
    async def predict(self, model_id: PyObjectId, features: Dict[str, float]) -> Tuple[float, str]:
        """
        Make a prediction using a trained model.
        
        Args:
            model_id: Model ID
            features: Feature dictionary with key-value pairs
            
        Returns:
            Tuple of (prediction, target_key)
            
        Raises:
            ValueError: If model not found or artifact file not found
        """
        db = get_database()
        model_object_id = self._to_object_id(model_id)
        model_dict = await db.models.find_one({"_id": model_object_id})
        
        if model_dict is None:
            raise ValueError(f"Model not found: {model_id}")
        
        model_schema = Model(**model_dict)
        feature_keys = model_schema.feature_keys
        target_key = model_schema.target_key
        artifact_path = model_schema.artifact_path
        
        if not os.path.exists(artifact_path):
            raise ValueError(f"Model artifact not found: {artifact_path}")
        
        model = joblib.load(artifact_path)
        X = self._build_X_from_features(features, feature_keys)
        prediction = model.predict(X)[0]
        
        return float(prediction), target_key
    
    def _build_X_from_features(self, features: Dict[str, float], feature_keys: List[str]) -> List[List[float]]:
        """
        Build X matrix from features dictionary using feature_keys order.
        
        Args:
            features: Feature dictionary
            feature_keys: Ordered list of feature keys
            
        Returns:
            X matrix (2D list with single row)
        """
        row = [features.get(key, 0.0) for key in feature_keys]
        return [row]


def get_training_service() -> TrainingService:
    return TrainingService()
