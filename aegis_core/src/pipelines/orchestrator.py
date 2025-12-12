from aegis_core.pipelines.components import ModelLifecycle
from aegis_core.config.logging_config import logger

class AutoRetrainer:
    def __init__(self):
        self.lifecycle = ModelLifecycle()

    def run_pipeline(self, trigger_reason: str):
        """
        Executes the full retraining pipeline sequentially.
        """
        logger.info(f"🚀 Starting Auto-Retraining Pipeline. Trigger: {trigger_reason}")
        
        try:
            # Step 1: Ingest
            dataset = self.lifecycle.ingest_new_data("drift_batch_001")
            
            # Step 2: Train
            weights = self.lifecycle.retrain_model(dataset)
            
            # Step 3: Validate
            self.lifecycle.validate_model(weights)
            
            # Step 4: Deploy
            version = self.lifecycle.register_model(weights)
            
            logger.info(f"✅ Pipeline Complete. System Healed. New Version: {version}")
            return True
            
        except Exception as e:
            logger.critical(f"❌ Pipeline Failed: {e}")
            return False