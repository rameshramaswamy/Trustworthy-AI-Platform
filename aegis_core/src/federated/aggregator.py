import torch
from typing import List, Dict
from aegis_core.config.logging_config import logger

class FedAvgAggregator:
    @staticmethod
    def aggregate(updates: List[Dict[str, torch.Tensor]]) -> Dict[str, torch.Tensor]:
        """
        Federated Averaging Algorithm.
        w_global = sum(w_local_i) / N
        """
        if not updates:
            return None

        logger.info(f"➕ [Aggregator] Averaging updates from {len(updates)} clients...")
        
        # Initialize with first client's weights
        avg_weights = {k: v.clone() for k, v in updates[0].items()}
        
        # Sum remaining
        for i in range(1, len(updates)):
            for k, v in updates[i].items():
                avg_weights[k] += v
                
        # Divide by N
        n_clients = len(updates)
        for k in avg_weights.keys():
            avg_weights[k] = avg_weights[k] / n_clients
            
        return avg_weights