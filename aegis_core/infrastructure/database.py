from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import Column, String, DateTime, Integer, Text
from datetime import datetime
from aegis_core.config.settings import settings

Base = declarative_base()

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
    ingested_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String, default="SUCCESS")

# Async Engine
# Note: changing postgresql:// to postgresql+asyncpg:// for async driver
db_url = settings.DB_URI.replace("postgresql://", "postgresql+asyncpg://")
engine = create_async_engine(db_url, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)