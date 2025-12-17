"""Preprocess module router."""
from fastapi import APIRouter
from app.modules.preprocess import controller

router = APIRouter()

# Include controller routes
router.include_router(controller.router, tags=["preprocess"])
