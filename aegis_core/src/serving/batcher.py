import asyncio
import torch
import time
from typing import List, Tuple
from dataclasses import dataclass
from aegis_core.config.logging_config import logger

@dataclass
class BatchRequest:
    image_tensor: torch.Tensor
    text_tensor: torch.Tensor
    future: asyncio.Future

class DynamicBatcher:
    def __init__(self, model_engine, batch_size=4, latency_budget=0.1):
        """
        Args:
            model_engine: Reference to the engine running the model
            batch_size: Max requests to group
            latency_budget: Max time (seconds) to wait to fill a batch
        """
        self.engine = model_engine
        self.batch_size = batch_size
        self.latency_budget = latency_budget
        self.queue = asyncio.Queue()
        self.loop = asyncio.get_event_loop()
        self.running = True
        
        # Start the consumer loop
        self.loop.create_task(self.process_batches())

    async def predict(self, img_tensor, text_tensor):
        """Public API: Add to queue and wait for result"""
        future = self.loop.create_future()
        req = BatchRequest(img_tensor, text_tensor, future)
        await self.queue.put(req)
        return await future

    async def process_batches(self):
        logger.info("🚀 Dynamic Batcher Started")
        while self.running:
            batch: List[BatchRequest] = []
            
            # 1. Wait for first item
            item = await self.queue.get()
            batch.append(item)
            
            # 2. Try to fill batch within latency budget
            end_time = time.time() + self.latency_budget
            while len(batch) < self.batch_size:
                timeout = end_time - time.time()
                if timeout <= 0:
                    break
                try:
                    # Non-blocking peek with timeout
                    item = await asyncio.wait_for(self.queue.get(), timeout=timeout)
                    batch.append(item)
                except asyncio.TimeoutError:
                    break
            
            # 3. Process the Batch
            if batch:
                await self._run_inference(batch)

    async def _run_inference(self, batch: List[BatchRequest]):
        try:
            # Stack inputs
            img_batch = torch.cat([b.image_tensor for b in batch], dim=0)
            text_batch = torch.cat([b.text_tensor for b in batch], dim=0)
            
            # Offload to GPU Thread
            # We call a specialized batch_predict method on the engine
            results = await self.loop.run_in_executor(
                self.engine.executor, 
                self.engine.predict_batch_sync, 
                img_batch, 
                text_batch
            )
            
            # Distribute results back to futures
            for req, result in zip(batch, results):
                if not req.future.done():
                    req.future.set_result(result)
                    
        except Exception as e:
            logger.error(f"Batch Inference Failed: {e}")
            for req in batch:
                if not req.future.done():
                    req.future.set_exception(e)