#!/usr/bin/env python3
"""Run the voice-python service."""
import sys
from pathlib import Path

# Add the services/voice-python directory to Python path
service_dir = Path(__file__).parent
sys.path.insert(0, str(service_dir))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8001, reload=True)

