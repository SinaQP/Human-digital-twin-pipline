---
description: "FastAPI architecture inspired by NestJS: modules/controllers/services/repositories/DTO."
alwaysApply: true
globs: ["app/**/*.py"]
---

# Architecture Rules (FastAPI ~ NestJS)

## Module structure (mandatory)
- Every feature lives under `app/modules/<name>/`.
- Each module MUST contain: `module.py`, `controller.py`, `service.py`, `repository.py`, `schemas.py`.
- `module.py` exports a `router` and includes sub-routers.

## Controller rules
- Controllers only define routes and call services.
- No DB access in controllers.
- Use Pydantic DTOs from `schemas.py` for request/response.

## Service rules
- Services contain business logic.
- Services call repositories; no direct ORM usage outside repositories.

## Repository rules
- Repositories do data access only.
- No business rules inside repositories.

## App wiring
- `create_app()` in `app/app_factory.py` registers module routers.
- `app/main.py` only creates `app = create_app()`.

## Conventions
- Use explicit dependency providers: `get_<x>_service`, `get_<x>_repo`.
- Keep modules independent; avoid circular imports.
