import pydicom
import io
import os
import asyncio
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from aegis_core.security.privacy_engine import PrivacyEngine
from aegis_core.connectors.minio_client import ObjectStorageClient
from aegis_core.infrastructure.database import IngestionLog, AsyncSessionLocal
from aegis_core.config.logging_config import logger

class DicomIngestionPipeline:
    def __init__(self):
        self.privacy = PrivacyEngine()
        self.storage = ObjectStorageClient()
        # Thread pool to handle blocking MinIO uploads
        self.executor = ThreadPoolExecutor(max_workers=5)

    def _compute_hash(self, data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    async def process_file(self, file_path: str):
        """
        Async orchestration: Load -> Anonymize -> Hash -> Upload -> Log DB
        """
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            return None

        async with AsyncSessionLocal() as db:
            try:
                # 1. CPU Bound: Load & Anonymize (Run in Executor if very heavy, ok here)
                ds = pydicom.dcmread(file_path)
                
                # Capture original ID hash for audit linking (never store raw PII)
                orig_id_hash = self._compute_hash(getattr(ds, 'PatientID', '').encode())
                
                clean_ds = self.privacy.anonymize_dicom(ds)
                meta_modality = getattr(ds, "Modality", "UNKNOWN")
                meta_body = getattr(ds, "BodyPartExamined", "UNKNOWN")
                meta_date = getattr(ds, "StudyDate", "19000101")
                meta_mfg = getattr(ds, "Manufacturer", "UNKNOWN")                
                # Serialize
                with io.BytesIO() as buffer:
                    clean_ds.save_as(buffer)
                    clean_bytes = buffer.getvalue()

                # 2. Integrity Check
                file_hash = self._compute_hash(clean_bytes)

                # 3. IO Bound: Upload (Offload to ThreadPool)
                loop = asyncio.get_running_loop()
                new_filename = f"{clean_ds.PatientID}_{clean_ds.SOPInstanceUID}.dcm"
                
                location = await loop.run_in_executor(
                    self.executor, 
                    self.storage.upload_dicom, 
                    new_filename, 
                    clean_bytes
                )

                # 4. DB Bound: Persist Audit Log
                log_entry = IngestionLog(
                    original_patient_hash=orig_id_hash,
                    anonymized_patient_id=clean_ds.PatientID,
                    s3_path=location,
                    file_hash=file_hash,
                    status="SUCCESS",
                    # NEW FIELDS
                    modality=meta_modality,
                    body_part=meta_body,
                    study_date=meta_date,
                    manufacturer=meta_mfg
                )
                db.add(log_entry)
                await db.commit()
                
                logger.info(f"✅ Async Ingested: {location} (Hash: {file_hash[:8]}...)")
                return location

            except Exception as e:
                logger.error(f"❌ Failed processing {file_path}: {e}")
                # Log failure to DB?
                return None