import os
from aegis_core.trust.client import FabricConnector, MockConnector
from aegis_core.config.logging_config import logger

class AuditSidecar:
    """
    The Bridge between AI and Blockchain.
    Ensures main thread is never blocked by Ledger latency.
    """
    def __init__(self):
        # Auto-select connector based on Env
        env = os.getenv("ENV", "development")
        if env == "production":
            self.ledger = FabricConnector()
        else:
            self.ledger = MockConnector()

    async def record_inference_event(self, image_hash: str, prediction_score: float, risk_level: str, request_id: str):
        """
        Called by FastAPI background tasks.
        """
        model_version = "v1.0.0" # Ideally fetched from ModelEngine
        
        # Create Output Hash (Integrity Check)
        # We hash the score to prove the prediction wasn't altered
        output_payload = f"{prediction_score:.5f}_{risk_level}"
        import hashlib
        output_hash = hashlib.sha256(output_payload.encode()).hexdigest()

        logger.info(f"📝 [Sidecar] Processing Audit for {request_id}")
        
        success = await self.ledger.commit_audit(
            tx_id=request_id,
            input_hash=image_hash,
            output_hash=output_hash,
            model_ver=model_version,
            risk=risk_level
        )
        
        if success:
            logger.info(f"✅ [Sidecar] Audit Finalized on Ledger.")
        else:
            logger.critical(f"❌ [Sidecar] Audit Failed! Data Integrity Risk.")