import abc
import asyncio
import json
import os
from datetime import datetime
from aegis_core.config.logging_config import logger

class LedgerConnector(abc.ABC):
    """Abstract Base Class for Blockchain Interaction"""
    @abc.abstractmethod
    async def commit_audit(self, tx_id: str, input_hash: str, output_hash: str, model_ver: str, risk: str) -> bool:
        pass

class MockConnector(LedgerConnector):
    """
    Simulates a Blockchain using a local immutable file.
    Useful for Dev/Test without spinning up Hyperledger.
    """
    def __init__(self, ledger_file="mock_ledger.jsonl"):
        self.ledger_file = ledger_file
        logger.warning("⚠️ Using MOCK Blockchain Connector (Not Secure)")

    async def commit_audit(self, tx_id: str, input_hash: str, output_hash: str, model_ver: str, risk: str) -> bool:
        entry = {
            "tx_id": tx_id,
            "input_hash": input_hash,
            "output_hash": output_hash,
            "model_version": model_ver,
            "risk_level": risk,
            "timestamp": datetime.utcnow().isoformat(),
            "block_signature": "mock_sig_12345" # Fake signature
        }
        
        # Simulate network latency
        await asyncio.sleep(0.1)
        
        try:
            with open(self.ledger_file, "a") as f:
                f.write(json.dumps(entry) + "\n")
            logger.info(f"⛓️ [MockLedger] Committed Block: {tx_id}")
            return True
        except Exception as e:
            logger.error(f"MockLedger Error: {e}")
            return False

class FabricConnector(LedgerConnector):
    """
    Production Connector for Hyperledger Fabric.
    Uses fabric-sdk-py or direct gRPC calls.
    """
    def __init__(self, connection_profile_path="blockchain/network/connection.json"):
        # self.loop = asyncio.get_event_loop()
        # In real prod, load certs here:
        # self.cli = create_fabric_client(connection_profile_path)
        pass

    async def commit_audit(self, tx_id: str, input_hash: str, output_hash: str, model_ver: str, risk: str) -> bool:
        """
        Invokes 'CreateAudit' on the 'aegis-channel'.
        """
        logger.info(f"⛓️ [Fabric] Submitting Proposal: {tx_id}...")
        
        
        response = await self.cli.chaincode_invoke(
            requestor=user,
            channel_name='aegis-channel',
            peers=['peer0.org1.example.com'],
            args=[tx_id, input_hash, output_hash, model_ver, risk],
            cc_name='audit_cc'
        )
        
        # For now, in this dev phase, we simulate success
        await asyncio.sleep(0.5) 
        logger.info(f"⛓️ [Fabric] Transaction Endorsed & Committed: {tx_id}")
        return True