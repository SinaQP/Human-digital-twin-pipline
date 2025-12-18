"""Application factory for creating and configuring the FastAPI app."""
from fastapi import FastAPI

from app.config import settings
from app.database import connect_to_mongo, close_mongo_connection, initialize_indexes
from app.modules.ingestion import module as ingestion_module
from app.modules.health import module as health_module
from app.modules.preprocess import module as preprocess_module
from app.modules.training import module as training_module

def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    Registers all module routers here.
    """
    app = FastAPI(
        title="Human Digital Twin Pipeline",
        description="FastAPI application with NestJS-inspired architecture",
        version="1.0.0",
    )

    # Register module routers
    app.include_router(ingestion_module.router, prefix="/api", tags=["ingestion"])
    app.include_router(health_module.router, tags=["health"])
    app.include_router(preprocess_module.router, prefix="/api", tags=["preprocess"])
    app.include_router(training_module.router, prefix="/api", tags=["training"])

    @app.on_event("startup")
    async def startup_event():
        """Initialize database connection and create indexes on startup."""
        await connect_to_mongo(settings.mongodb_url, settings.mongodb_database)
        await initialize_indexes()

    @app.on_event("shutdown")
    async def shutdown_event():
        """Close database connection on shutdown."""
        await close_mongo_connection()

    return app
