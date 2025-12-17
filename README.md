# Human Digital Twin Pipeline

FastAPI application

## Architecture

This project follows a modular architecture pattern inspired by NestJS:

- **Modules**: Each feature lives under `app/modules/<name>/`
- **Controllers**: Define routes and call services (no DB access)
- **Services**: Contain business logic (call repositories)
- **Repositories**: Handle data access only
- **Schemas**: Pydantic DTOs for request/response validation

## Project Structure

```
app/
├── main.py              # Application entry point
├── app_factory.py       # Application factory (registers module routers)
└── modules/             # Feature modules
    └── <module_name>/
        ├── module.py    # Module router registration
        ├── controller.py
        ├── service.py
        ├── repository.py
        └── schemas.py
```

## Setup

1. Create and activate virtual environment:
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## Development

When creating a new module:
1. Create a new directory under `app/modules/<name>/`
2. Implement the required files: `module.py`, `controller.py`, `service.py`, `repository.py`, `schemas.py`
3. Register the router in `app/app_factory.py`
