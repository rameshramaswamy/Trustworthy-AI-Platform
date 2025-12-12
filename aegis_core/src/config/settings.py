from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # App
    APP_NAME: str = "Aegis Health Core"
    ENV: str = "production"
    
    # Storage (MinIO)
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_BUCKET_IMAGING: str = "aegis-imaging-v1"
    MINIO_SECURE: bool = False  # Set True for Production HTTPS
    
    # Database
    DB_URI: str = "postgresql://admin:securepassword123@localhost:5432/aegis_metadata"
    
    # Model Specs
    IMAGE_SIZE: int = 224
    TEXT_MAX_LEN: int = 128
    
    # Security Policy
    PII_TAGS_TO_REMOVE: List[str] = [
        'PatientName', 'PatientID', 'BirthDate', 'PatientSex', 'OtherPatientIDs'
    ]

    class Config:
        env_file = ".env"
        case_sensitive = True

# Global Instance
settings = Settings()