"""Controller for training module routes."""
from fastapi import APIRouter, HTTPException
from app.modules.training import service
from app.modules.training.dtos import TrainRunRequest, TrainRunResponse, TrainingJobOut, PrepareDatasetResponse, ModelOut, PredictRequest, PredictResponse
from app.modules.training.constants import JOB_STATUS_PREPARED
from app.common.types import PyObjectId

router = APIRouter()


@router.post(
    "/train/run",
    response_model=TrainRunResponse,
    summary="Create and run training job",
    description="Create a new training job after validating that the preprocess job is done",
    tags=["training"]
)
async def run_training(request: TrainRunRequest) -> TrainRunResponse:
    training_service = service.get_training_service()
    
    try:
        return await training_service.create_and_run_job(request)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/train/jobs/{training_job_id}",
    response_model=TrainingJobOut,
    summary="Get training job status",
    description="Retrieve the status and details of a training job",
    tags=["training"]
)
async def get_training_job(training_job_id: str) -> TrainingJobOut:
    try:
        job_object_id = PyObjectId(training_job_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid training job ID format")
    
    training_service = service.get_training_service()
    
    try:
        return await training_service.get_training_job(job_object_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/train/jobs/{training_job_id}/prepare",
    response_model=PrepareDatasetResponse,
    summary="Prepare dataset for training",
    description="Prepare dataset by loading windows, building X/y, and splitting into train/test sets",
    tags=["training"]
)
async def prepare_dataset(training_job_id: str) -> PrepareDatasetResponse:
    try:
        job_object_id = PyObjectId(training_job_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid training job ID format")
    
    training_service = service.get_training_service()
    
    try:
        train_rows, test_rows = await training_service.prepare_dataset(job_object_id)
        return PrepareDatasetResponse(
            job_id=job_object_id,
            train_rows=train_rows,
            test_rows=test_rows,
            status=JOB_STATUS_PREPARED
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/train/jobs/{training_job_id}/train",
    response_model=dict,
    summary="Train model for training job",
    description="Train a Ridge regression model for the given training job",
    tags=["training"]
)
async def train_model_endpoint(training_job_id: str) -> dict:
    try:
        job_object_id = PyObjectId(training_job_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid training job ID format")
    
    training_service = service.get_training_service()
    
    try:
        model_id = await training_service.train_model(job_object_id)
        return {"model_id": str(model_id), "status": "done"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/models/{model_id}",
    response_model=ModelOut,
    summary="Get model metadata",
    description="Retrieve model metadata including metrics, feature keys, and artifact path",
    tags=["training"]
)
async def get_model(model_id: str) -> ModelOut:
    try:
        model_object_id = PyObjectId(model_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid model ID format")
    
    training_service = service.get_training_service()
    
    model = await training_service.get_model(model_object_id)
    if model is None:
        raise HTTPException(status_code=404, detail=f"Model not found: {model_id}")
    
    return model


@router.post(
    "/models/{model_id}/predict",
    response_model=PredictResponse,
    summary="Make prediction using model",
    description="Make a prediction using the trained model with provided features",
    tags=["training"]
)
async def predict(model_id: str, request: PredictRequest) -> PredictResponse:
    try:
        model_object_id = PyObjectId(model_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid model ID format")
    
    training_service = service.get_training_service()
    
    try:
        prediction, target_key = await training_service.predict(model_object_id, request.features)
        return PredictResponse(
            prediction=prediction,
            target_key=target_key
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
