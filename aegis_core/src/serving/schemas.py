from pydantic import BaseModel
from typing import List, Optional

class PredictionResponse(BaseModel):
    diagnosis_score: float
    risk_level: str
    audit_id: str
    audit_id: str

class XAIResponse(BaseModel):
    heatmap_base64: str
    top_contributing_words: List[str]

class ClinicalInferenceResponse(BaseModel):
    prediction: PredictionResponse
    explanation: XAIResponse