**Aegis Health Core** is a next-generation healthcare AI platform designed to solve the "Black Box" problem in medical diagnostics. It combines **Multimodal Deep Learning** (Imaging + Clinical Text) with **Blockchain-based Immutability** to create a system that is not only accurate but fully audible, explainable, and privacy-preserving.

---

## High-Level Architecture

The platform operates on a **Hybrid Event-Driven Microservices** architecture, separating the **Data Plane** (Off-chain, HIPAA-compliant) from the **Trust Plane** (On-chain, Immutable Ledger).

```mermaid
graph TD
    subgraph "Hospital Edge (Secure Zone)"
        Input[EHR & PACS Data] --> Privacy[Privacy Engine (PII Scrub)]
        Privacy --> Ingest[Async Ingestion Pipeline]
    end

    subgraph "Core Platform (Kubernetes)"
        Ingest --> MinIO[(MinIO Object Store)]
        Ingest --> Postgres[(Metadata DB)]

        MinIO --> Train[Training Engine]
        Postgres --> Train

        Train --> ModelReg[Model Registry]
    end

    subgraph "Inference & Explainability"
        API[FastAPI Gateway] --> Batcher[Dynamic Batcher]
        Batcher --> Engine[JIT Inference Engine]
        Engine --> XAI[Lazy XAI (Grad-CAM)]
    end

    subgraph "Trust Plane (Blockchain)"
        Sidecar[Audit Sidecar] --> Fabric[Hyperledger Fabric]
        Engine --> Sidecar
    end

    subgraph "MLOps & Federation"
        Drift[Reservoir Drift Monitor] --> Alert[Alert Manager]
        FL_Server[Federated Aggregator] <--> FL_Client[Hospital FL Client]
    end
```

---

## Key Features by Phase

### Phase 1: The Foundation (Data Mesh)

- **Privacy First:** Automatic PII scrubbing (DICOM tags & Text) via `Presidio`.
- **Async Ingestion:** High-throughput, non-blocking upload pipeline using `asyncio`.
- **Storage:** Hybrid storage using **MinIO** (Images) and **PostgreSQL** (Metadata/logs).
- **Streaming:** Custom PyTorch `StreamingDataset` with local disk caching for terabyte-scale training.

### Phase 2: Serving & Explainability (The Brain)

- **Multimodal AI:** Late-fusion architecture combining ResNet (Vision) and BERT (Text).
- **Performance:** **JIT Compilation** (`torch.jit.trace`), **FP16** Half-Precision, and **Dynamic Batching**.
- **Explainable AI (XAI):** On-demand **Grad-CAM** heatmaps and text attribution.
- **Smart Caching:** `TTLCache` for sub-millisecond repeated inference.

### Phase 3: The Trust Plane (Blockchain)

- **Immutable Audit:** Every inference request/response hash is anchored to **Hyperledger Fabric**.
- **Sidecar Pattern:** Asynchronous background auditing to ensure zero latency impact on clinical workflows.
- **Integrity:** SHA-256 fingerprinting of input data and model weights.

### Phase 4: MLOps & Hardening (Self-Healing)

- **Drift Detection:** **Reservoir Sampling** algorithm to monitor data drift with constant memory usage.
- **Automated Retraining:** Event-driven pipelines triggered by drift thresholds.
- **Security:** Secrets management via **HashiCorp Vault**.
- **Data Contracts:** `Pandera` schema validation to reject malformed medical data.
- **Feedback Loop:** Mechanisms to reconcile AI predictions with delayed Ground Truth (Lab results).

### Phase 5: Federated Learning (Scale)

- **Privacy-Preserving Training:** Hospitals train locally; only encrypted gradients leave the firewall.
- **Protocol:** Custom Async FL Protocol (Hello, Train, Update, Bye).
- **Security:** Application-layer encryption for weight updates.
- **Aggregation:** FedAvg algorithm with Blockchain versioning for Global Models.

---

## Technology Stack

| Domain             | Technology                          |
| :----------------- | :---------------------------------- |
| **Language**       | Python 3.9+, Go (Chaincode)         |
| **Deep Learning**  | PyTorch, TorchVision, Captum (XAI)  |
| **API & Web**      | FastAPI, Uvicorn, Pydantic          |
| **Infrastructure** | Docker, Kubernetes, Nginx           |
| **Storage**        | MinIO (S3 Compatible), PostgreSQL   |
| **Blockchain**     | Hyperledger Fabric / Mock Ledger    |
| **MLOps**          | Evidently AI, Pandera, MLflow Logic |
| **Security**       | HashiCorp Vault, Fernet Encryption  |

---

## Getting Started

### Prerequisites

- Python 3.9+
- Docker & Docker Compose

### 1. Installation

Clone the repository and run the setup script to generate the scaffolding.

```bash
# 1. Clone Repo
git clone https://github.com/your-org/aegis-health.git
cd aegis-health

# 2. Generate Project Structure (If starting from scratch)
python create_scaffolding.py

# 3. Create Virtual Environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# 4. Install Dependencies
pip install -r aegis_core/requirements.txt
```

### 2. Infrastructure Setup

Start the supporting services (MinIO, Postgres, Vault).

```bash
cd aegis_core/infrastructure
docker-compose up -d
```

- **MinIO Console:** `http://localhost:9001` (User: `minioadmin` / Pass: `minioadmin`)
- **Vault:** `http://localhost:8200`

---

## Running the Testbeds

The platform includes 5 distinct testbeds to verify each layer of the architecture.

### Phase 1: Foundation Verification

Tests data ingestion, PII scrubbing, and local training loop.

```bash
python -m aegis_core.testbed_phase1
```

### Phase 2: Inference & XAI

Tests the FastAPI server, JIT optimization, and Grad-CAM generation.

```bash
python -m aegis_core.testbed_phase2_optimized
```

### Phase 3: Blockchain Audit

Tests the sidecar mechanism and ledger writing (Mock Ledger).

```bash
python -m aegis_core.testbed_phase3
```

### Phase 4: MLOps & Drift

Tests reservoir sampling, alert deduplication, and the self-healing pipeline.

```bash
python -m aegis_core.testbed_phase4_final
```

### Phase 5: Federated Learning Simulation

Simulates a Central HQ and 2 Hospital Nodes training collaboratively.

```bash
python -m aegis_core.testbed_phase5
```

---

## Project Structure

```text
aegis_core/
├── config/             # Pydantic Settings & Logging
├── infrastructure/     # Docker-compose & Database Models
├── src/
│   ├── connectors/     # MinIO & Postgres Clients
│   ├── federated/      # Federated Learning Logic (Server/Client)
│   ├── ingestion/      # DICOM/FHIR Adapters
│   ├── mlops/          # Drift, Alerting, Feedback, Schema
│   ├── model/          # PyTorch Architectures & Datasets
│   ├── pipelines/      # Orchestration Logic
│   ├── security/       # Privacy Engine & Vault Client
│   ├── serving/        # FastAPI, Batching, JIT Engine
│   ├── trust/          # Blockchain Client & Sidecar
│   └── xai/            # Grad-CAM & Attribution Logic
└── tests/              # Unit Tests
```

---

## License

This project is licensed under the Apache 2.0 License - see the LICENSE file for details.
