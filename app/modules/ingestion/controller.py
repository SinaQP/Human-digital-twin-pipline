"""Controller for ingestion endpoints."""
from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from app.modules.ingestion.service import upload_file
from app.modules.ingestion.dtos import UploadResponse

router = APIRouter()

SUPPORTED_FORMATS = ["long", "wide"]
DEFAULT_FILENAME = "unknown"
DEFAULT_CONTENT_TYPE = "text/csv"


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
    is_valid_format = format in SUPPORTED_FORMATS
    if not is_valid_format:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format: {format}. Supported formats: {', '.join(SUPPORTED_FORMATS)}"
        )
    
    try:
        file_content = await file.read()
        filename = file.filename or DEFAULT_FILENAME
        content_type = file.content_type or DEFAULT_CONTENT_TYPE
        
        upload_response = await upload_file(
            file_content=file_content,
            filename=filename,
            content_type=content_type,
            format=format
        )
        return upload_response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
