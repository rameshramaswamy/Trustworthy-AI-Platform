import torch
import numpy as np
from PIL import Image
import io
import asyncio
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from cachetools import TTLCache # Time-To-Live Cache

from aegis_core.model.architecture import AegisMultimodalNet
from aegis_core.xai.vision_explainer import GradCAM, apply_heatmap_on_image
from aegis_core.config.logging_config import logger
from aegis_core.serving.config import serving_settings
from aegis_core.serving.batcher import DynamicBatcher

class ModelEngine:
    """
    The Core Inference Orchestrator.
    Integrates:
      - FP16 Optimization
      - JIT Graph Compilation
      - Dynamic Batching
      - Lazy XAI (GradCAM)
      - Response Caching
    """
    def __init__(self):
        self.model = None          # Standard PyTorch Model (for XAI)
        self.jit_model = None      # JIT Traced Model (for Fast Inference)
        self.grad_cam = None
        self.batcher = None
        
        # Concurrency & Caching
        self.executor = ThreadPoolExecutor(max_workers=serving_settings.MAX_WORKERS)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Cache: 10 mins TTL, Max 1000 items
        self.cache = TTLCache(maxsize=1000, ttl=600)

    def load(self):
        logger.info(f"⚡ Loading Model Engine on: {self.device}")
        
        # 1. Load Standard Model (Needed for Gradients/XAI)
        self.model = AegisMultimodalNet().to(self.device)
        self.model.eval()
        
        # 2. Optimization: FP16 (Half Precision)
        if self.device.type == 'cuda':
            logger.info("   -> Enabling FP16 (Half Precision)")
            self.model.half()

        # 3. Setup XAI Hooks (On Standard Model)
        target_layer = self.model.vision_conv[-3]
        self.grad_cam = GradCAM(self.model, target_layer)

        # 4. Optimization: JIT Compilation (For Fast Path)
        logger.info("   -> Compiling JIT Graph...")
        dummy_img = torch.randn(1, 1, 224, 224).to(self.device)
        dummy_txt = torch.randint(0, 1000, (1, 20)).to(self.device)
        
        if self.device.type == 'cuda':
            dummy_img = dummy_img.half()
            
        try:
            # Trace the model for optimized execution
            self.jit_model = torch.jit.trace(self.model, (dummy_img, dummy_txt))
            self.jit_model.eval()
        except Exception as e:
            logger.warning(f"❌ JIT Failed: {e}. Fallback to standard model.")
            self.jit_model = self.model

        # 5. Initialize Dynamic Batcher
        # Passes 'self' so batcher can call 'predict_batch_sync'
        self.batcher = DynamicBatcher(self, batch_size=8, latency_budget=0.05)
        
        logger.info("✅ Model Engine Ready.")

    def preprocess_image(self, image_bytes: bytes):
        """CPU-Bound: Transforms bytes to Tensor & Numpy Array"""
        pil_image = Image.open(io.BytesIO(image_bytes)).convert('L').resize((224, 224))
        img_np = np.array(pil_image)
        
        # Normalize
        img_tensor = torch.tensor(img_np, dtype=torch.float32) / 255.0
        img_tensor = img_tensor.unsqueeze(0).unsqueeze(0)
        
        return img_tensor, img_np

    def predict_batch_sync(self, img_batch, text_batch):
        """
        FAST PATH CALLBACK: Called by DynamicBatcher.
        Uses JIT Model + FP16. No Gradients.
        """
        img_batch = img_batch.to(self.device)
        text_batch = text_batch.to(self.device)

        if self.device.type == 'cuda':
            img_batch = img_batch.half()

        with torch.no_grad():
            # Use JIT model for max speed
            outputs = self.jit_model(img_batch, text_batch)
        
        # Return list of scores (no heatmaps)
        return outputs.detach().cpu().numpy().flatten().tolist()

    def predict_single_with_xai_sync(self, img_tensor, text_tensor, img_np):
        """
        SLOW PATH: Called directly by Executor.
        Uses Standard Model + GradCAM.
        """
        img_tensor = img_tensor.to(self.device)
        text_tensor = text_tensor.to(self.device)
        
        if self.device.type == 'cuda':
            img_tensor = img_tensor.half()

        # Enable Gradients for XAI
        img_tensor.requires_grad = True
        
        # Inference
        output = self.model(img_tensor, text_tensor)
        score = output.item()
        
        # Generate Heatmap
        heatmap = self.grad_cam.generate_heatmap(img_tensor, text_tensor)
        
        # Post-Process Visualization
        color_heatmap = apply_heatmap_on_image(
            np.repeat(img_np[:, :, np.newaxis], 3, axis=2), 
            heatmap
        )
        
        return score, color_heatmap

    async def predict(self, image_bytes: bytes, text_input: str, generate_xai: bool = False):
        """
        Main Entrypoint.
        Routes to Batcher (Fast) or XAI (Slow) based on flag.
        """
        start_time = time.perf_counter()

        # 1. Check Cache
        cache_key = hashlib.sha256(image_bytes + text_input.encode() + str(generate_xai).encode()).hexdigest()
        if cache_key in self.cache:
            return self.cache[cache_key]

        loop = asyncio.get_running_loop()

        # 2. Preprocess (CPU Offload)
        img_tensor, img_np = await loop.run_in_executor(
            self.executor, self.preprocess_image, image_bytes
        )
        
        # Tokenize Text
        tokens = [hash(w) % 10000 for w in text_input.split()]
        tokens = tokens[:20] + [0] * (20 - len(tokens))
        text_tensor = torch.tensor([tokens])

        # 3. Execution Routing
        if not generate_xai:
            # === FAST PATH (Batcher + JIT) ===
            # The batcher manages the queue and calls predict_batch_sync
            # Returns just the score
            score = await self.batcher.predict(img_tensor, text_tensor)
            heatmap_np = None
        else:
            # === SLOW PATH (Direct + XAI) ===
            # Bypasses batcher to avoid gradient hook complexity
            score, heatmap_np = await loop.run_in_executor(
                self.executor, 
                self.predict_single_with_xai_sync, 
                img_tensor, 
                text_tensor, 
                img_np
            )

        # 4. Finalize & Cache
        proc_time = (time.perf_counter() - start_time) * 1000
        result = (score, heatmap_np, proc_time)
        
        self.cache[cache_key] = result
        return result