import os
import hvac
from cachetools import TTLCache, cached
from threading import Lock
from aegis_core.config.logging_config import logger

class SecretsManager:
    """
    Enterprise Secrets Management.
    Features:
    - Automatic Authentication
    - TTL Caching (5 mins) to reduce network calls
    - Thread-safe access
    """
    def __init__(self):
        self.vault_addr = os.getenv("VAULT_ADDR", "http://localhost:8200")
        self.vault_token = os.getenv("VAULT_TOKEN", "root")
        self.mount_point = "aegis-kv"
        self.client = None
        self._lock = Lock()
        
        # Cache secrets for 300 seconds (5 minutes)
        self._cache = TTLCache(maxsize=100, ttl=300)

        self._connect()

    def _connect(self):
        try:
            self.client = hvac.Client(url=self.vault_addr, token=self.vault_token)
            if self.client.is_authenticated():
                logger.info("🔒 [Vault] Connected & Authenticated.")
            else:
                logger.warning("⚠️ [Vault] Auth Failed. Running in Fallback Mode.")
                self.client = None
        except Exception as e:
            logger.error(f"⚠️ [Vault] Connection Error: {e}")
            self.client = None

    def get_secret(self, path: str, key: str) -> str:
        """
        Thread-safe, Cached Secret Retrieval.
        """
        cache_key = f"{path}/{key}"
        
        # 1. Check Memory Cache
        if cache_key in self._cache:
            return self._cache[cache_key]

        with self._lock:
            # Double-check locking pattern
            if cache_key in self._cache:
                return self._cache[cache_key]

            val = self._fetch_from_source(path, key)
            self._cache[cache_key] = val
            return val

    def _fetch_from_source(self, path: str, key: str) -> str:
        # 2. Try Vault
        if self.client:
            try:
                response = self.client.secrets.kv.v2.read_secret_version(
                    mount_point=self.mount_point,
                    path=path
                )
                secret_val = response['data']['data'].get(key)
                if secret_val:
                    return secret_val
            except Exception as e:
                logger.debug(f"[Vault] Lookup failed for {path}: {e}")

        # 3. Fallback to Env Vars
        env_var = f"{path.upper()}_{key.upper()}"
        val = os.getenv(env_var)
        if val:
            return val
            
        # 4. Hard Fail in Prod
        if os.getenv("ENV") == "production":
            raise RuntimeError(f"CRITICAL: Secret {path}/{key} missing in Vault and Env.")
        
        return "mock_secret_value" # Dev fallback

# Global Singleton
secrets = SecretsManager()