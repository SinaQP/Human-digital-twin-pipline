"""Health check module router."""
from fastapi import APIRouter
from app.modules.health import controller

router = APIRouter()

# Include controller routes
router.include_router(controller.router, tags=["health"])
