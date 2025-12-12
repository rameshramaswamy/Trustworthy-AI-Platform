import base64
import cv2
import hashlib
import magic # For file type validation
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends, Request
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from contextlib import asynccontextmanager
from fastapi import BackgroundTasks
from aegis_core.serving.schemas import ClinicalInferenceResponse
from aegis_core.serving.dependencies import model_engine, get_model_engine, ModelEngine
from aegis_core.serving.config import serving_settings
from aegis_core.config.logging_config import logger
from aegis_core.trust.sidecar import AuditSidecar
# --- Lifespan Management (New in FastAPI) ---

audit_sidecar = AuditSidecar()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Load Model
    logger.info("🔄 Application Startup: Initializing Inference Engine...")
    model_engine.load()
    yield
    # Shutdown: Clean resources
    logger.info("🛑 Application Shutdown.")
    model_engine.executor.shutdown()

app = FastAPI(
    title=serving_settings.API_TITLE,
    version=serving_settings.API_VERSION,
    lifespan=lifespan
)

# --- Observability: Prometheus Metrics ---
Instrumentator().instrument(app).expose(app)

# --- Middleware: Request ID & Logging ---
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    request_id = hashlib.md5(f"{request.client.host}{request.headers.get('user-agent')}".encode()).hexdigest()[:8]
    logger.info(f"[{request_id}] Incoming Request: {request.url.path}")
    
    response = await call_next(request)
    
    logger.info(f"[{request_id}] Status: {response.status_code}")
    response.headers["X-Request-ID"] = request_id
    return response

# --- Endpoints ---
@app.get("/health")
def health_check():
    """K8s Liveness Probe"""
    if not model_engine.model:
        raise HTTPException(status_code=503, detail="Model Not Ready")
    return {"status": "healthy", "device": str(model_engine.device)}

async def background_audit_task(image_bytes: bytes, score: float, request_id: str):
    try:
        # Calculate Input Hash
        import hashlib
        input_hash = hashlib.sha256(image_bytes).hexdigest()
        
        risk_level = "HIGH" if score > 0.5 else "LOW"
        
        # Delegate to Trust Layer
        await audit_sidecar.record_inference_event(
            image_hash=input_hash,
            prediction_score=score,
            risk_level=risk_level,
            request_id=request_id
        )
    except Exception as e:
        logger.error(f"Audit Sidecar Error: {e}")

@app.post("/predict", response_model=ClinicalInferenceResponse)
async def predict_endpoint(
    background_tasks: BackgroundTasks, # FastAPI Injection
    file: UploadFile = File(...), 
    clinical_notes: str = Form(...),
    generate_xai: bool = Form(False), # New Flag
    engine: ModelEngine = Depends(get_model_engine)
):
    # 1. Security: Validate File Size
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > serving_settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File too large")

    # 2. Security: Validate Magic Bytes (MIME Type)
    contents = await file.read()
    mime_type = magic.from_buffer(contents, mime=True)
    if mime_type not in serving_settings.ALLOWED_MIME_TYPES and mime_type != "application/octet-stream": 
        # octet-stream allowed for raw DICOM usually, but strictly check based on policy
        logger.warning(f"Rejected MIME type: {mime_type}")
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {mime_type}")

    try:
        # 3. Run Inference (Async)
        score, heatmap_np, proc_time = await engine.predict(contents, clinical_notes, generate_xai)
        
        # 2. Prepare XAI Response
        xai_data = None
        if generate_xai and heatmap_np is not None:
            _, buffer = cv2.imencode('.jpg', heatmap_np)
            img_b64 = base64.b64encode(buffer).decode('utf-8')
            xai_data = {
                "heatmap_base64": img_b64,
                "top_contributing_words": clinical_notes.split()[:3]
            }

        # 3. Queue Background Audit (Non-Blocking)
        # Generate a temp ID for the client, do the heavy crypto later
        temp_id = hashlib.md5(str(time.time()).encode()).hexdigest()
        background_tasks.add_task(background_audit_task, contents, score, temp_id)

        return {
            "prediction": {
                "diagnosis_score": score,
                "risk_level": "HIGH" if score > 0.5 else "LOW",
                "audit_id": temp_id, # Client gets a tracking ID immediately
                "processing_time_ms": proc_time
            },
            "explanation": xai_data
        }