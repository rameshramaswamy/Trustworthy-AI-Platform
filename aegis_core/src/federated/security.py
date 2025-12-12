import pickle
from cryptography.fernet import Fernet
from aegis_core.config.logging_config import logger

class FLSecurity:
    """
    Handles encryption of model weights during transit.
    Simulates SSL/TLS + Application Layer Encryption.
    """
    def __init__(self, key=None):
        # In Prod, manage this via Vault (Phase 4)
        self.key = key or Fernet.generate_key()
        self.cipher = Fernet(self.key)

    def encrypt_weights(self, weights: dict) -> bytes:
        """Serialize -> Encrypt"""
        data = pickle.dumps(weights)
        return self.cipher.encrypt(data)

    def decrypt_weights(self, token: bytes) -> dict:
        """Decrypt -> Deserialize"""
        data = self.cipher.decrypt(token)
        return pickle.loads(data)

# Shared Key for Simulation (In real world, exchange via PKI)
shared_security = FLSecurity()