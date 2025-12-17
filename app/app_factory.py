"""Application factory for creating and configuring the FastAPI app."""
from fastapi import FastAPI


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

    # Register module routers here
    # Example: app.include_router(example_module.router, prefix="/api/example", tags=["example"])

    return app
