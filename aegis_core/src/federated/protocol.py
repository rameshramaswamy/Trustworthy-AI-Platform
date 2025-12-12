from pydantic import BaseModel
from typing import Dict, List, Optional

class FLMessage(BaseModel):
    """Standard Message for Client-Server Communication"""
    type: str  # HELLO, TRAIN, UPDATE, BYE
    sender_id: str
    round_id: int
    payload: Optional[bytes] = None # Serialized Weights
    meta: Optional[Dict] = {}

class FLConfig(BaseModel):
    min_clients: int = 2
    rounds: int = 3
    epochs_per_round: int = 1