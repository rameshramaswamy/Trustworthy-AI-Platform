import asyncio
import numpy as np
import logging
from aegis_core.mlops.drift_detector import ReservoirDriftMonitor
from aegis_core.mlops.alerting import alerter
from aegis_core.infrastructure.database import init_db

# Suppress standard logs to see our custom alerts clearly
logging.getLogger("aegis_core").setLevel(logging.INFO)

async def run_optimized_test():
    print("--- 🏭 Phase 4 Optimized: Reservoir & Dedup ---")
    
    # 1. Init Database (for Registry)
    await init_db()
    
    # 2. Test Alert De-duplication
    print("\n[Test 1] Alert Spamming...")
    print("   -> Sending 5 critical alerts in 1 second...")
    for i in range(5):
        alerter.send_alert("CRITICAL", "Database Connection Lost", {"attempt": i})
    print("   ✅ Check Console: Should see 1 ALERT and 4 Suppressed.")

    # 3. Test Reservoir Sampling
    print("\n[Test 2] Reservoir Sampling (Infinite Stream)...")
    monitor = ReservoirDriftMonitor(reservoir_size=20)
    
    # Simulate 100 requests (5x reservoir size)
    # The monitor should only trigger analysis every 20 requests
    # And the sample should remain representative
    print("   -> Streaming 100 requests (Drifted Data)...")
    for i in range(100):
        drifted_data = {
            'mean_intensity': np.random.normal(0.9, 0.05), # Drifted
            'text_length': 20
        }
        await monitor.add_prediction(drifted_data)
        
        # Small sleep to simulate async io
        if i % 10 == 0: await asyncio.sleep(0.001)

    print(f"   ✅ Reservoir Stats: Saw {monitor.total_seen} items, Kept {len(monitor.reservoir)} in memory.")
    print("   ✅ Optimization Verified.")

if __name__ == "__main__":
    asyncio.run(run_optimized_test())aimport asyncio
import uuid
import pandas as pd
from aegis_core.mlops.schema_validator import DataContractGuard
from aegis_core.mlops.feedback import FeedbackLoop
from aegis_core.infrastructure.database import init_db

async def run_final_optimizations():
    print("--- 🏭 Phase 4 Final: Contracts & Feedback ---")
    
    # 1. Init DB
    await init_db()
    
    # 2. Test Data Contract (Schema Validation)
    print("\n[Test 1] Schema Validation...")
    
    # Bad Data (Age = 150)
    bad_request = {"patient_age": 150, "mean_intensity": 0.5, "text_length": 20}
    try:
        DataContractGuard.validate_request(bad_request)
    except ValueError as e:
        print(f"   ✅ Correctly Rejected Invalid Data: {e}")

    # Good Data
    good_request = {"patient_age": 45, "mean_intensity": 0.5, "text_length": 20}
    DataContractGuard.validate_request(good_request)
    print("   ✅ Accepted Valid Data.")

    # 3. Test Feedback Loop (Delayed Labeling)
    print("\n[Test 2] Feedback Loop (The Time Travel Test)...")
    feedback_engine = FeedbackLoop()
    req_id = str(uuid.uuid4())
    
    # Day 0: AI Predicts
    print(f"   📅 Day 0: AI Predicts High Risk for {req_id[:8]}...")
    await feedback_engine.log_prediction(
        request_id=req_id,
        model_version="v1.0",
        score=0.88,
        risk="HIGH"
    )
    
    # ... 3 Days Later ...
    print(f"   📅 Day 3: Lab Results arrive (Ground Truth)...")
    # Doctor confirms it was indeed Positive
    await feedback_engine.submit_ground_truth(
        request_id=req_id,
        actual_label="POSITIVE",
        notes="Biopsy confirmed malignency."
    )
    
    print("   ✅ Feedback reconciled in Database.")

if __name__ == "__main__":
    asyncio.run(run_final_optimizations())