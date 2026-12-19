# ml/config.py
import os
from pathlib import Path

DEFAULT_MODEL_PATH = Path(__file__).with_name("model.joblib")

def model_path() -> Path:
    return Path(os.getenv("MODEL_PATH", DEFAULT_MODEL_PATH))
