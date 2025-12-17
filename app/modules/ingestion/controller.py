"""Controller for ingestion endpoints."""
from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from app.modules.ingestion.service import upload_file
from app.modules.ingestion.dtos import UploadResponse

router = APIRouter()


@router.post(
    "/ingest/upload",
    response_model=UploadResponse,
    summary="Upload and process data file",
    description="Upload a file in long format and process it into raw measurements. "
                "The file should be a CSV with columns: subject_id, timestamp, signal_name, value.",
    responses={
        200: {
            "description": "File uploaded and processed successfully",
        },
        400: {
            "description": "Invalid request parameters or file format",
        },
        422: {
            "description": "Validation error",
        },
    },
)
async def upload_data_file(
    file: UploadFile = File(..., description="Data file to upload (CSV format)"),
    format: str = Query(..., description="Data format: 'long' or 'wide'", examples=["long"]),
) -> UploadResponse:
    """
    Upload and process a data file.
    
    Args:
        file: The uploaded file (multipart/form-data)
        format: Data format ('long' or 'wide')
    
    Returns:
        UploadResponse with ingestion_id and processing statistics
    """
    # Validate format
    if format not in ["long", "wide"]:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format: {format}. Supported formats: 'long', 'wide'"
        )
    
    try:
        file_content = await file.read()
        
        result = await upload_file(
            file_content=file_content,
            filename=file.filename or "unknown",
            content_type=file.content_type or "text/csv",
            format=format
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
