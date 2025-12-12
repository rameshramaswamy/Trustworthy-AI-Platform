import pandas as pd
import numpy as np
import random
import asyncio
from aegis_core.config.logging_config import logger
from aegis_core.mlops.alerting import alerter

class ReservoirDriftMonitor:
    def __init__(self, reservoir_size=100, reference_path=None):
        self.reservoir_size = reservoir_size
        self.reservoir = [] 
        self.total_seen = 0 # N count
        
        # Load Reference Data (Simulated)
        self.reference_data = pd.DataFrame({
            'mean_intensity': np.random.normal(0.5, 0.1, 1000),
            'text_length': np.random.normal(50, 10, 1000).astype(int)
        })

    async def add_prediction(self, features: dict):
        """
        OPTIMIZATION: Algorithm R for Reservoir Sampling.
        Ensures unbiased sampling of the stream with fixed memory usage.
        """
        self.total_seen += 1
        
        # 1. Fill Reservoir first
        if len(self.reservoir) < self.reservoir_size:
            self.reservoir.append(features)
        else:
            # 2. Randomly replace elements with probability k/n
            j = random.randint(0, self.total_seen - 1)
            if j < self.reservoir_size:
                self.reservoir[j] = features

        # 3. Trigger analysis periodically (e.g., every 'size' items seen)
        # In reservoir sampling, we analyze the *current state* of the reservoir
        if self.total_seen % self.reservoir_size == 0:
            # Snapshot the reservoir for analysis
            snapshot = list(self.reservoir)
            await self._analyze_snapshot(snapshot)

    async def _analyze_snapshot(self, batch):
        # Offload heavy math
        loop = asyncio.get_running_loop()
        drift_detected = await loop.run_in_executor(None, self._check_drift_stats, batch)
        
        if drift_detected:
            alerter.send_alert("WARNING", "Drift Detected in Reservoir", {"n": self.total_seen})

    def _check_drift_stats(self, batch):
        """Simple Statistical Check (lighter than Evidently for High Throughput)"""
        current_df = pd.DataFrame(batch)
        
        # Optimization: Use KS-Test or simple Mean comparison instead of heavy Evidently
        # for real-time checks.
        ref_mean = self.reference_data['mean_intensity'].mean()
        curr_mean = current_df['mean_intensity'].mean()
        
        # Threshold: 20% deviation
        if abs(curr_mean - ref_mean) / ref_mean > 0.2:
            return True
        return False