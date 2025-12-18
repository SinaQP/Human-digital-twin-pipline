"""Training module router."""
from fastapi import APIRouter
from app.modules.training import controller

router = APIRouter()

# Include controller routes
router.include_router(controller.router, tags=["training"])
