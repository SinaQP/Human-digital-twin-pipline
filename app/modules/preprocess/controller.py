"""Preprocess controller."""
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from app.modules.preprocess import service
from app.modules.preprocess.dtos import (
    PreprocessRunRequest,
    PreprocessRunResponse,
    PreprocessJobOut,
    ProcessedCountResponse,
)
from app.common.types import PyObjectId

router = APIRouter()


@router.post(
    "/preprocess/run",
    response_model=PreprocessRunResponse,
    summary="Create and run preprocessing job",
    description="Create a new preprocessing job and start processing in the background",
    tags=["preprocess"]
)
async def run_preprocessing(
    request: PreprocessRunRequest,
    background_tasks: BackgroundTasks
) -> PreprocessRunResponse:
    """Create a preprocessing job and start processing."""
    preprocess_service = service.get_preprocess_service()
    
    job_id, status = await preprocess_service.create_and_run_job(request)
    
    from app.modules.preprocess.constants import DEFAULT_TARGET_SIGNAL
    target_signal = DEFAULT_TARGET_SIGNAL
    
    background_tasks.add_task(
        preprocess_service.run_preprocessing,
        job_id,
        request.ingestion_id,
        request.window_size_sec,
        request.step_sec,
        request.aggregations,
        target_signal,
    )
    
    return PreprocessRunResponse(job_id=job_id, status=status)


@router.get(
    "/preprocess/jobs/{job_id}",
    response_model=PreprocessJobOut,
    summary="Get preprocessing job status",
    description="Retrieve the status and details of a preprocessing job",
    tags=["preprocess"]
)
async def get_job_status(job_id: str) -> PreprocessJobOut:
    """Get preprocessing job by ID."""
    try:
        job_object_id = PyObjectId(job_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid job ID format")
    
    preprocess_service = service.get_preprocess_service()
    
    try:
        return await preprocess_service.get_job(job_object_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get(
    "/processed/count",
    response_model=ProcessedCountResponse,
    summary="Get processed windows count",
    description="Get the count of processed windows for an ingestion (sanity check)",
    tags=["preprocess"]
)
async def get_processed_count(
    ingestion_id: str = Query(..., description="Ingestion ID to count processed windows for")
) -> ProcessedCountResponse:
    """Get count of processed windows for an ingestion."""
    try:
        ingestion_object_id = PyObjectId(ingestion_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ingestion ID format")
    
    preprocess_service = service.get_preprocess_service()
    count = await preprocess_service.get_processed_count(ingestion_object_id)
    
    return ProcessedCountResponse(count=count)
