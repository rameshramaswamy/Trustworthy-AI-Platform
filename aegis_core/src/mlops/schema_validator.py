import pandera as pa
from pandera.typing import DataFrame, Series
from pydantic import BaseModel, validator
from aegis_core.config.logging_config import logger

# 1. Input Payload Schema (Single Request)
class InferenceRequestSchema(BaseModel):
    patient_age: int
    mean_intensity: float
    text_length: int
    
    @validator('patient_age')
    def age_must_be_realistic(cls, v):
        if v < 0 or v > 120:
            raise ValueError('Age must be between 0 and 120')
        return v

# 2. Batch Data Schema (For Retraining/Drift)
class TrainingBatchSchema(pa.SchemaModel):
    mean_intensity: Series[float] = pa.Field(ge=0.0, le=1.0) # Normalized pixels
    text_length: Series[int] = pa.Field(ge=0)
    confidence: Series[float] = pa.Field(ge=0.0, le=1.0, nullable=True)
    
    class Config:
        coerce = True # Try to convert types automatically

class DataContractGuard:
    @staticmethod
    def validate_request(data: dict):
        """
        Validates a single inference request.
        Raises error if data violates medical constraints.
        """
        try:
            # Pydantic validation
            validated = InferenceRequestSchema(**data)
            return validated.dict()
        except Exception as e:
            logger.warning(f"🛡️ [Data Contract] Rejected Malformed Request: {e}")
            raise ValueError(f"Data Contract Violation: {e}")

    @staticmethod
    def validate_batch(df):
        """
        Validates a DataFrame before sending to Drift Monitor or Retraining.
        """
        try:
            return TrainingBatchSchema.validate(df, lazy=True)
        except pa.errors.SchemaErrors as err:
            logger.error(f"🛡️ [Data Contract] Batch Validation Failed: {err.failure_cases}")
            return None