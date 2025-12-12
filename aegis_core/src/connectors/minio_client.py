from minio import Minio
from minio.error import S3Error
import io
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from aegis_core.config.settings import settings
from aegis_core.config.logging_config import logger

class StorageConnectionError(Exception):
    pass

class ObjectStorageClient:
    def __init__(self):
        try:
            self.client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE
            )
            self._ensure_bucket(settings.MINIO_BUCKET_IMAGING)
        except Exception as e:
            logger.critical(f"Failed to connect to Object Storage: {e}")
            raise StorageConnectionError(f"MinIO Unreachable: {e}")

    def _ensure_bucket(self, bucket_name):
        if not self.client.bucket_exists(bucket_name):
            self.client.make_bucket(bucket_name)
            logger.info(f"Created bucket: {bucket_name}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((S3Error, ConnectionError))
    )
    def upload_dicom(self, file_name: str, dicom_data: bytes) -> str:
        """
        Uploads data with exponential backoff retries.
        """
        data_stream = io.BytesIO(dicom_data)
        try:
            self.client.put_object(
                settings.MINIO_BUCKET_IMAGING,
                file_name,
                data_stream,
                length=len(dicom_data),
                content_type="application/dicom"
            )
            path = f"s3://{settings.MINIO_BUCKET_IMAGING}/{file_name}"
            logger.debug(f"Uploaded artifact: {path}")
            return path
        except Exception as e:
            logger.error(f"Upload failed for {file_name}: {e}")
            raise