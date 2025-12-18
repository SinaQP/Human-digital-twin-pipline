"""Controller for training module routes."""
from fastapi import APIRouter, HTTPException
from app.modules.training import service
from app.modules.training.dtos import TrainRunRequest, TrainRunResponse, TrainingJobOut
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
