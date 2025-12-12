import asyncio
from typing import Dict
from aegis_core.federated.protocol import FLMessage, FLConfig
from aegis_core.federated.aggregator import FedAvgAggregator
from aegis_core.federated.security import shared_security
from aegis_core.model.architecture import AegisMultimodalNet
from aegis_core.config.logging_config import logger

# Import Phase 3 Component for Blockchain Registration
# (Assuming Phase 3 MockConnector/FabricConnector is available)
from aegis_core.trust.client import MockConnector 

class CentralFLServer:
    def __init__(self, config: FLConfig):
        self.config = config
        self.global_model = AegisMultimodalNet()
        self.clients: Dict[str, asyncio.Queue] = {} # Client ID -> Client's Inbox
        self.inbox = asyncio.Queue()
        self.ledger = MockConnector() # For registering global models

    def register_client(self, client_id: str, client_queue: asyncio.Queue):
        self.clients[client_id] = client_queue

    async def run_server(self):
        logger.info("🏢 [HQ] FL Server Online.")
        
        # Wait for clients to connect
        connected_clients = 0
        while connected_clients < self.config.min_clients:
            msg = await self.inbox.get()
            if msg.type == "HELLO":
                logger.info(f"🏢 [HQ] Client {msg.sender_id} Connected.")
                connected_clients += 1
        
        logger.info("🏢 [HQ] Minimum clients reached. Starting FL Rounds...")

        for round_id in range(1, self.config.rounds + 1):
            await self._run_round(round_id)

        # Shutdown
        await self._broadcast(FLMessage(type="BYE", sender_id="HQ", round_id=0))

    async def _run_round(self, round_id: int):
        logger.info(f"=== 🔄 Starting Global Round {round_id} ===")
        
        # 1. Distribute Global Model
        current_weights = self.global_model.state_dict()
        payload = shared_security.encrypt_weights(current_weights)
        
        await self._broadcast(FLMessage(
            type="TRAIN", 
            sender_id="HQ", 
            round_id=round_id, 
            payload=payload
        ))

        # 2. Collect Updates
        updates = []
        clients_responded = 0
        
        while clients_responded < len(self.clients):
            msg = await self.inbox.get()
            if msg.type == "UPDATE" and msg.round_id == round_id:
                logger.info(f"🏢 [HQ] Received Update from {msg.sender_id}")
                
                # Decrypt
                client_weights = shared_security.decrypt_weights(msg.payload)
                updates.append(client_weights)
                clients_responded += 1

        # 3. Aggregate (FedAvg)
        new_global_weights = FedAvgAggregator.aggregate(updates)
        self.global_model.load_state_dict(new_global_weights)
        
        # 4. Phase 3 Integration: Register on Blockchain
        await self._register_on_chain(round_id, new_global_weights)

    async def _broadcast(self, msg: FLMessage):
        for q in self.clients.values():
            await q.put(msg)

    async def _register_on_chain(self, round_id, weights):
        # Hash the weights for integrity
        import hashlib
        import pickle
        w_bytes = pickle.dumps(weights)
        w_hash = hashlib.sha256(w_bytes).hexdigest()
        
        tx_id = f"FL_ROUND_{round_id}_{w_hash[:8]}"
        
        # Commit to Ledger (Audit Trail)
        await self.ledger.commit_audit(
            tx_id=tx_id,
            input_hash="FL_AGGREGATION",
            output_hash=w_hash,
            model_ver=f"v5.0.round{round_id}",
            risk="LOW"
        )
        logger.info(f"⛓️ [HQ] Global Model Round {round_id} anchored to Blockchain: {w_hash[:8]}")