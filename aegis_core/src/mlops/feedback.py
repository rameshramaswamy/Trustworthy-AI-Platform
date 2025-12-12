from sqlalchemy.future import select
from aegis_core.infrastructure.database import AsyncSessionLocal, PredictionFeedback
from aegis_core.config.logging_config import logger

class FeedbackLoop:
    async def log_prediction(self, request_id, model_ver, score, risk):
        """Called immediately after inference"""
        async with AsyncSessionLocal() as db:
            entry = PredictionFeedback(
                request_id=request_id,
                model_version=model_ver,
                predicted_score=score,
                predicted_risk=risk
            )
            db.add(entry)
            await db.commit()

    async def submit_ground_truth(self, request_id: str, actual_label: str, notes: str = ""):
        """
        Called days later by the Doctor/Lab System.
        """
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(PredictionFeedback).where(PredictionFeedback.request_id == request_id))
            record = result.scalars().first()
            
            if not record:
                logger.error(f"❌ Feedback received for unknown Request ID: {request_id}")
                return False
                
            record.actual_diagnosis = actual_label
            record.feedback_notes = notes
            await db.commit()
            
            # Calculate Accuracy on the fly (Simplified)
            ai_label = "POSITIVE" if record.predicted_risk == "HIGH" else "NEGATIVE"
            is_correct = (ai_label == actual_label)
            
            logger.info(f"📝 [Feedback] ID: {request_id} | AI: {ai_label} vs Actual: {actual_label} | Correct: {is_correct}")
            return True