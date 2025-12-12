from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, String, DateTime, Integer, Text
from datetime import datetime
from aegis_core.config.settings import settings
from sqlalchemy import Column, String, DateTime, Integer, Text, Index
from sqlalchemy import Boolean, Float

Base = declarative_base()

class PredictionFeedback(Base):
    """
    Stores the link between AI Prediction and Doctor's Confirmation.
    """
    __tablename__ = "prediction_feedback"

    request_id = Column(String, primary_key=True) # From Inference
    model_version = Column(String)
    
    predicted_score = Column(Float)
    predicted_risk = Column(String)
    
    # The Ground Truth (Arrives later)
    actual_diagnosis = Column(String, nullable=True) # e.g., "POSITIVE", "NEGATIVE"
    feedback_notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
    
class ModelVersion(Base):
    """
    Registry Table: Tracks Model Lineage.
    """
    __tablename__ = "model_registry"

    version_id = Column(String, primary_key=True) # e.g., v1.0.0
    s3_weights_path = Column(String, nullable=False)
    training_dataset_id = Column(String)
    accuracy_metric = Column(Float)
    is_active_prod = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class IngestionLog(Base):
    """
    Audit Table: Tracks every file entering the system.
    """
    __tablename__ = "ingestion_logs"

    id = Column(Integer, primary_key=True, index=True)
    original_patient_hash = Column(String, index=True) # Hashed for privacy
    anonymized_patient_id = Column(String, index=True)
    s3_path = Column(String, nullable=False)
    file_hash = Column(String, nullable=False) # SHA256 integrity check
    modality = Column(String, index=True)    # CT, MR, XR
    body_part = Column(String, index=True)   # HEAD, CHEST
    study_date = Column(String)              # YYYYMMDD
    manufacturer = Column(String)
    ingested_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="SUCCESS")
    # Composite Index for faster queries
    __table_args__ = (
        Index('idx_cohort_search', 'modality', 'body_part'),
    )

# Async Engine
# Note: changing postgresql:// to postgresql+asyncpg:// for async driver
db_url = settings.DB_URI.replace("postgresql://", "postgresql+asyncpg://")
engine = create_async_engine(db_url, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)