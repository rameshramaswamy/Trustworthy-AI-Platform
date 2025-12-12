from aegis_core.serving.engine import ModelEngine

# Global Singleton
model_engine = ModelEngine()

async def get_model_engine():
    """Dependency Provider"""
    if model_engine.model is None:
        # In case startup failed or lazy loading is needed
        model_engine.load()
    return model_engine