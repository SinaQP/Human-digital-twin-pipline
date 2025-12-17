"""Ingestion module router."""
from fastapi import APIRouter
from app.modules.ingestion import controller

router = APIRouter()

# Include controller routes
router.include_router(controller.router, tags=["ingestion"])

