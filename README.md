# End-to-End Human Digital Twin Prototyping Pipeline

**End-to-End Human Digital Twin Prototyping Pipeline (Ingestion → Preprocess → Train → Predict)**

A complete pipeline for ingesting physiological data, preprocessing it into windows with feature extraction, training baseline models, and serving predictions. Built with FastAPI and MongoDB for production-ready ML workflows with full job tracking and reproducibility.

---

## Key Features

- **CSV Ingestion (Long/Wide)**: Upload CSV files in long format (`subject_id,timestamp,signal_name,value`) or wide format for flexible data input
- **Raw Storage in MongoDB**: All raw measurements are stored in MongoDB with ingestion tracking and statistics
- **Windowing + Feature Extraction**: Sliding window preprocessing with configurable aggregations (mean, std, min, max, last) for signal features
- **Baseline Training (Ridge)**: Train Ridge regression models for time-series prediction tasks
- **Model Registry + Artifact Persistence**: Models are registered in MongoDB with metadata and saved as joblib artifacts to disk
- **Predict API**: Real-time prediction endpoint for serving trained models
- **Job Tracking & Reproducibility**: Every preprocessing and training run gets a unique job_id with full configuration tracking for reproducibility

---

## Architecture Diagram

```
┌─────────────┐
│   CSV File  │
│  (Long/Wide)│
└──────┬──────┘
       │
       ▼
┌──────────────────────┐
│  Ingestion Service   │
│  POST /api/ingest/   │
│  /upload             │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐      ┌──────────────────┐
│  MongoDB Collections │      │ raw_measurements │
│  • ingestions        │      │ (time-series)    │
│  • raw_measurements  │      └──────────────────┘
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐
│ Preprocess Service   │
│ POST /api/preprocess/│
│ /run                 │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐      ┌──────────────────┐
│  MongoDB Collections │      │ processed_windows│
│  • preprocess_jobs   │      │ (features +      │
│  • processed_windows │      │  target)         │
└──────┬───────────────┘      └──────────────────┘
       │
       ▼
┌──────────────────────┐
│ Training Service     │
│ POST /api/train/run  │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐      ┌──────────────────┐
│  MongoDB Collections │      │ artifacts/models/│
│  • training_jobs     │      │ • {model_id}.joblib│
│  • models            │      └──────────────────┘
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐
│  Predict API         │
│  POST /api/models/   │
│  {model_id}/predict  │
└──────────────────────┘
```

---

## Quickstart

### Prerequisites

- **Python 3.8+**
- **MongoDB 4.4+** (local installation or Docker)

### Installation

1. **Clone the repository** (if applicable) or navigate to the project directory:
```bash
cd human-digital-twin-pipline
```

2. **Create and activate virtual environment**:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Set up MongoDB**:

   **Option A: Local MongoDB**
   - Ensure MongoDB is running on `localhost:27017`
   - Database name defaults to `human_digital_twin` (configurable via environment variables)

   **Option B: Docker**
   ```bash
   docker run -d -p 27017:27017 --name mongodb mongo:latest
   ```

5. **Configure environment (optional)**:
   Create a `.env` file in the project root:
   ```env
   MONGODB_URL=mongodb://localhost:27017
   MONGODB_DATABASE=human_digital_twin
   ```

6. **Run the application**:
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

7. **Access API documentation**:
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`

### Step-by-Step Pipeline Execution

1. **Upload sample CSV**:
```bash
curl -X POST "http://localhost:8000/api/ingest/upload?format=long" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@sample_data.csv"
```

2. **Run preprocessing** (use the `ingestion_id` from step 1):
```bash
curl -X POST "http://localhost:8000/api/preprocess/run" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "ingestion_id": "YOUR_INGESTION_ID",
    "window_size_sec": 60,
    "step_sec": 30,
    "aggregations": ["mean", "std", "min", "max", "last"]
  }'
```

3. **Check preprocessing status**:
```bash
curl -X GET "http://localhost:8000/api/preprocess/jobs/{job_id}" \
  -H "accept: application/json"
```

4. **Run training** (use the `preprocess_job_id` from step 2):
```bash
curl -X POST "http://localhost:8000/api/train/run" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "preprocess_job_id": "YOUR_PREPROCESS_JOB_ID",
    "model_type": "ridge",
    "target_key": "HR_next",
    "train_ratio": 0.8
  }'
```

5. **Prepare dataset** (optional, done automatically if needed):
```bash
curl -X POST "http://localhost:8000/api/train/jobs/{training_job_id}/prepare" \
  -H "accept: application/json"
```

6. **Train model**:
```bash
curl -X POST "http://localhost:8000/api/train/jobs/{training_job_id}/train" \
  -H "accept: application/json"
```

7. **Make predictions** (use the `model_id` from training):
```bash
curl -X POST "http://localhost:8000/api/models/{model_id}/predict" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "features": {
      "HR_mean": 75.5,
      "HR_std": 2.1,
      "EDA_mean": 0.12,
      "EDA_std": 0.05
    }
  }'
```

---

## API Examples

### Health Check
```bash
curl -X GET "http://localhost:8000/healthz" -H "accept: application/json"
```

### Ingestion - Upload CSV File
```bash
# Long format CSV
curl -X POST "http://localhost:8000/api/ingest/upload?format=long" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@data.csv"
```

**Response:**
```json
{
  "ingestion_id": "6570a1b2c3d4e5f6a7b8c9d0",
  "rows_read": 1000,
  "rows_inserted": 995,
  "rows_failed": 5
}
```

### Preprocessing - Create and Run Job
```bash
curl -X POST "http://localhost:8000/api/preprocess/run" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "ingestion_id": "6570a1b2c3d4e5f6a7b8c9d0",
    "window_size_sec": 60,
    "step_sec": 30,
    "aggregations": ["mean", "std", "min", "max", "last"]
  }'
```

**Response:**
```json
{
  "job_id": "6570b2c3d4e5f6a7b8c9d0e1",
  "status": "queued"
}
```

### Training - Create and Run Training Job
```bash
curl -X POST "http://localhost:8000/api/train/run" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "preprocess_job_id": "6570b2c3d4e5f6a7b8c9d0e1",
    "model_type": "ridge",
    "target_key": "HR_next",
    "train_ratio": 0.8
  }'
```

**Response:**
```json
{
  "training_job_id": "6570c3d4e5f6a7b8c9d0e1f2",
  "status": "running"
}
```

### Prediction - Use Trained Model
```bash
curl -X POST "http://localhost:8000/api/models/6570d4e5f6a7b8c9d0e1f2a3/predict" \
  -H "accept: application/json" \
  -H "Content-Type: application/json" \
  -d '{
    "features": {
      "HR_mean": 72.5,
      "HR_std": 1.8,
      "HR_min": 70.0,
      "HR_max": 75.0,
      "HR_last": 73.2,
      "EDA_mean": 0.15,
      "EDA_std": 0.03
    }
  }'
```

**Response:**
```json
{
  "prediction": 74.2,
  "target_key": "HR_next"
}
```

---

## Data Contract

### CSV Format (Long)

The ingestion service accepts CSV files in **long format** with the following columns:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `subject_id` | string | Unique identifier for the subject | "subj_001" |
| `timestamp` | datetime | Measurement timestamp | "2024-01-15 10:30:00" |
| `signal_name` | string | Name of the signal/sensor | "HR", "EDA", "TEMP" |
| `value` | float | Signal value | 72.5 |

**Example CSV:**
```csv
subject_id,timestamp,signal_name,value
subj_001,2024-01-15 10:30:00,HR,72.5
subj_001,2024-01-15 10:30:01,EDA,0.12
subj_001,2024-01-15 10:30:02,TEMP,98.6
subj_002,2024-01-15 10:30:00,HR,68.3
```

### Raw Schema (MongoDB)

**Collection: `raw_measurements`**
```json
{
  "_id": ObjectId("..."),
  "ingestion_id": ObjectId("..."),
  "subject_id": "subj_001",
  "timestamp": ISODate("2024-01-15T10:30:00Z"),
  "signal_name": "HR",
  "value": 72.5
}
```

**Collection: `ingestions`**
```json
{
  "_id": ObjectId("..."),
  "created_at": ISODate("2024-01-15T10:00:00Z"),
  "filename": "data.csv",
  "content_type": "text/csv",
  "format": "long",
  "status": "stored_raw",
  "stats": {
    "rows_read": 1000,
    "rows_inserted": 995,
    "rows_failed": 5
  }
}
```

### Processed Windows Schema (MongoDB)

**Collection: `processed_windows`**
```json
{
  "_id": ObjectId("..."),
  "ingestion_id": ObjectId("..."),
  "subject_id": "subj_001",
  "window_start": ISODate("2024-01-15T10:30:00Z"),
  "window_end": ISODate("2024-01-15T10:31:00Z"),
  "features": {
    "HR_mean": 72.5,
    "HR_std": 1.2,
    "HR_min": 70.0,
    "HR_max": 75.0,
    "HR_last": 73.2,
    "EDA_mean": 0.12,
    "EDA_std": 0.03
  },
  "target": {
    "HR_next": 74.0
  }
}
```

**Features Dictionary**: Dynamic keys generated from `{signal_name}_{aggregation}` (e.g., `HR_mean`, `EDA_std`)

**Target Dictionary**: Contains the next value of the target signal (default: `HR_next`)

### Model Schema (MongoDB)

**Collection: `models`**
```json
{
  "_id": ObjectId("..."),
  "created_at": ISODate("2024-01-15T11:00:00Z"),
  "ingestion_id": ObjectId("..."),
  "preprocess_job_id": ObjectId("..."),
  "model_type": "ridge",
  "feature_keys": ["HR_mean", "HR_std", "HR_min", "HR_max", "HR_last", "EDA_mean"],
  "target_key": "HR_next",
  "metrics": {
    "mae": 2.15,
    "rmse": 2.87
  },
  "artifact_path": "artifacts/models/6570d4e5f6a7b8c9d0e1f2a3.joblib"
}
```

---

## Reproducibility

Every preprocessing and training run is fully tracked for reproducibility:

### Job IDs
- Each preprocessing run gets a unique `preprocess_job_id`
- Each training run gets a unique `training_job_id`
- Jobs are linked via `ingestion_id` and `preprocess_job_id` for full traceability

### Configuration Tracking

**Preprocess Job Config** (stored in `preprocess_jobs.config`):
- `window_size_sec`: Window duration in seconds
- `step_sec`: Step size between windows
- `target_signal`: Target signal name (default: "HR")
- `aggregations`: List of aggregation functions applied

**Training Job Config** (stored in `training_jobs.config`):
- `model_type`: Model type ("ridge" or "linear")
- `target_key`: Target key for prediction (e.g., "HR_next")
- `train_ratio`: Train/test split ratio

### Feature Keys Registration
- All feature keys (`feature_keys`) are recorded in the model metadata
- Feature order is preserved for consistent prediction inputs
- Target key (`target_key`) is explicitly stored

### Model Artifacts
- Models are saved as joblib files: `artifacts/models/{model_id}.joblib`
- Artifact path is stored in the model document for retrieval
- Model metadata includes all configuration needed to reproduce results

### Example: Reproducing a Training Run
1. Retrieve training job: `GET /api/train/jobs/{training_job_id}`
2. Extract config from the response
3. Use the same `preprocess_job_id` and config to rerun training
4. Compare metrics and artifacts

---

## Roadmap

### Phase 5: Stateful Twin Service
- Persistent state tracking per subject
- Real-time update mechanisms
- Stateful prediction workflows

### Monitoring Dashboard
- Real-time job monitoring and visualization
- Model performance tracking over time
- Data quality metrics and alerts

### Multi-horizon Targets
- Support for multiple prediction horizons (1-step, 5-step, 10-step ahead)
- Horizon-specific model variants

### Personalization
- Subject-specific model adaptation
- Transfer learning from population models
- Fine-tuning capabilities

### Additional Features
- Advanced model types (LSTM, Transformer-based)
- Feature engineering pipeline
- Hyperparameter optimization
- A/B testing framework for models

---

## License

This project is licensed under the MIT License.

## Citation

If you use this pipeline in your research, please cite:

```bibtex
@software{human_digital_twin_pipeline,
  title = {End-to-End Human Digital Twin Prototyping Pipeline},
  author = {Your Name},
  year = {2024},
  url = {https://github.com/yourusername/human-digital-twin-pipline}
}
```

---

## Project Structure

```
app/
├── main.py                  # Application entry point
├── app_factory.py           # Application factory (registers module routers)
├── config.py                # Configuration settings
├── database.py              # MongoDB connection and initialization
├── common/                  # Shared code across modules
│   ├── dtos.py             # Common DTOs
│   └── types.py            # Common types (PyObjectId, etc.)
└── modules/                 # Feature modules
    ├── health/             # Health check endpoints
    ├── ingestion/          # CSV ingestion service
    │   ├── controller.py
    │   ├── service.py
    │   ├── dtos.py
    │   ├── schemas.py
    │   └── mappers.py
    ├── preprocess/         # Windowing and feature extraction
    │   ├── controller.py
    │   ├── service.py
    │   ├── dtos.py
    │   ├── schemas.py
    │   ├── mappers.py
    │   └── constants.py
    └── training/           # Model training and prediction
        ├── controller.py
        ├── service.py
        ├── dtos.py
        ├── schemas.py
        ├── mappers.py
        └── constants.py
```

---

## Development

When creating a new module:
1. Create a new directory under `app/modules/<name>/`
2. Implement the required files: `module.py`, `controller.py`, `service.py`, `dtos.py`, `schemas.py`
3. Optionally add `mappers.py` for explicit DB-to-DTO mapping
4. Register the router in `app/app_factory.py`

See the architecture rules in `.cursor/rules/architecture/RULE.md` for detailed guidelines.
