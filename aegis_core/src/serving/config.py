from pydantic_settings import BaseSettings

class ServingSettings(BaseSettings):
    API_TITLE: str = "Aegis Inference Node"
    API_VERSION: str = "2.1.0"
    
    # Security
    MAX_UPLOAD_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_MIME_TYPES: list = ["image/jpeg", "image/png", "image/dicom"]
    
    # Concurrency
    MAX_WORKERS: int = 4  # Adjust based on CPU cores
    
    # Triton / Model Path
    MODEL_PATH: str = "model_v1.pt"
    USE_TRITON_BACKEND: bool = False # Set True if offloading to external Triton

serving_settings = ServingSettings()