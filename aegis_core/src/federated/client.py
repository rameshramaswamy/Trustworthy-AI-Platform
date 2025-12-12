import time
import torch
import asyncio
from aegis_core.model.architecture import AegisMultimodalNet
from aegis_core.federated.protocol import FLMessage
from aegis_core.federated.security import shared_security
from aegis_core.config.logging_config import logger

class HospitalFLClient:
    def __init__(self, hospital_id: str, server_queue: asyncio.Queue, client_queue: asyncio.Queue):
        self.hospital_id = hospital_id
        self.server_queue = server_queue # To send msg
        self.inbox = client_queue        # To receive msg
        
        # Initialize Local Model
        self.model = AegisMultimodalNet()
        self.optimizer = torch.optim.SGD(self.model.parameters(), lr=0.01)

    async def start(self):
        logger.info(f"🏥 [{self.hospital_id}] Client Started. Waiting for Server...")
        
        # 1. Handshake
        await self._send(FLMessage(type="HELLO", sender_id=self.hospital_id, round_id=0))

        while True:
            # 2. Receive Instruction
            msg: FLMessage = await self.inbox.get()
            
            if msg.type == "TRAIN":
                await self._train_round(msg)
            elif msg.type == "BYE":
                logger.info(f"🏥 [{self.hospital_id}] Training Complete. Shutting down.")
                break

    async def _train_round(self, msg: FLMessage):
        round_id = msg.round_id
        logger.info(f"🏥 [{self.hospital_id}] Starting Round {round_id} Training...")
        
        # 1. Update Local Model with Global Weights
        global_weights = shared_security.decrypt_weights(msg.payload)
        self.model.load_state_dict(global_weights)
        
        # 2. Local Training (Simulated)
        # In real life: Loop through self.train_loader
        self.model.train()
        await asyncio.sleep(0.5) # Simulating GPU work
        
        # Simulate Gradient Update (Perturb weights slightly)
        with torch.no_grad():
            for param in self.model.parameters():
                param.add_(torch.randn_like(param) * 0.01)

        # 3. Encrypt & Send Update
        updated_weights = self.model.state_dict()
        encrypted_payload = shared_security.encrypt_weights(updated_weights)
        
        await self._send(FLMessage(
            type="UPDATE",
            sender_id=self.hospital_id,
            round_id=round_id,
            payload=encrypted_payload,
            meta={"samples": 100}
        ))

    async def _send(self, msg: FLMessage):
        await self.server_queue.put(msg)