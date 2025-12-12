import asyncio
from aegis_core.federated.protocol import FLConfig
from aegis_core.federated.server import CentralFLServer
from aegis_core.federated.client import HospitalFLClient

async def run_federated_simulation():
    print("--- 🌍 Phase 5: Federated Learning Ecosystem ---")
    
    # 1. Setup Configuration
    config = FLConfig(min_clients=2, rounds=3)
    
    # 2. Initialize Server
    hq_server = CentralFLServer(config)
    
    # 3. Initialize Clients (Hospitals)
    # They communicate via Async Queues (Simulating Network Sockets)
    q_hosp_a = asyncio.Queue()
    q_hosp_b = asyncio.Queue()
    
    hospital_a = HospitalFLClient("Hospital_A_NYC", hq_server.inbox, q_hosp_a)
    hospital_b = HospitalFLClient("Hospital_B_LDN", hq_server.inbox, q_hosp_b)
    
    # Register communication channels
    hq_server.register_client(hospital_a.hospital_id, q_hosp_a)
    hq_server.register_client(hospital_b.hospital_id, q_hosp_b)
    
    # 4. Run Simulation
    print("\n🚀 Launching Distributed Nodes...")
    
    # Schedule all actors
    await asyncio.gather(
        hq_server.run_server(),
        hospital_a.start(),
        hospital_b.start()
    )
    
    print("\n✅ Federated Learning Simulation Complete.")
    print("   -> Global Model Updated via FedAvg.")
    print("   -> Audit Trail Anchored to Blockchain.")

if __name__ == "__main__":
    asyncio.run(run_federated_simulation())