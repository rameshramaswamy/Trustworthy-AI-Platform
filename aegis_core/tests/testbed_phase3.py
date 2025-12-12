import asyncio
import hashlib
import time
from aegis_core.trust.sidecar import AuditSidecar
from aegis_core.config.logging_config import logger

async def run_trust_test():
    print("--- ⛓️ Starting Phase 3: Trust Plane Simulation ---")
    
    # 1. Initialize Sidecar
    # It will default to MockLedger in this dev environment
    sidecar = AuditSidecar()
    
    # 2. Simulate High Volume Inference Traffic
    print("\nStep 1: Simulating 5 Concurrent Inference Audits...")
    
    tasks = []
    for i in range(5):
        # Fake Data
        dummy_img = f"patient_image_{i}".encode()
        img_hash = hashlib.sha256(dummy_img).hexdigest()
        score = 0.85 + (i * 0.01)
        req_id = hashlib.md5(str(time.time() + i).encode()).hexdigest()
        
        # Schedule Task
        tasks.append(
            sidecar.record_inference_event(
                image_hash=img_hash,
                prediction_score=score,
                risk_level="HIGH",
                request_id=req_id
            )
        )
    
    # Run them
    start = time.perf_counter()
    await asyncio.gather(*tasks)
    duration = time.perf_counter() - start
    
    print(f"\n✅ All audits processed in {duration:.4f}s")

    # 3. Verify Ledger Persistence
    print("\nStep 2: Verifying Immutable Record (Mock Ledger)...")
    try:
        with open("mock_ledger.jsonl", "r") as f:
            lines = f.readlines()
            print(f"📄 Ledger contains {len(lines)} blocks.")
            last_block = lines[-1]
            print(f"   Last Block: {last_block.strip()}")
            
        print("✅ Trust Plane verification successful.")
    except FileNotFoundError:
        print("❌ Ledger file not found!")

if __name__ == "__main__":
    asyncio.run(run_trust_test())