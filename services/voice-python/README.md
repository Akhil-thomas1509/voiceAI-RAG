# Voice Python Service

FastAPI service for real-time voice processing.

## Running the Service

### Option 1: Using the run script (from any directory)
```bash
python services/voice-python/run.py
```

### Option 2: Using uvicorn directly (from services/voice-python directory)
```bash
cd services/voice-python
uvicorn app.main:app --reload --port 8001
```

## Installation

```bash
pip install -r services/voice-python/requirements.txt
```

