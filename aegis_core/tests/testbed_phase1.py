import asyncio
import torch
import numpy as np
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import UID
from torch.utils.data import DataLoader

from aegis_core.infrastructure.database import init_db
from aegis_core.ingestion.dicom_adapter import DicomIngestionPipeline
from aegis_core.model.architecture import AegisMultimodalNet
from aegis_core.model.dataset import AegisStreamingDataset

def generate_dummy_dicom(filename, patient_id):
    """Helper to create fake DICOMs"""
    file_meta = FileMetaDataset()
    file_meta.MediaStorageSOPClassUID = UID('1.2.840.10008.5.1.4.1.1.2')
    file_meta.MediaStorageSOPInstanceUID = UID("1.2.3")
    file_meta.TransferSyntaxUID = UID('1.2.840.10008.1.2.1')

    ds = FileDataset(filename, {}, file_meta=file_meta, preamble=b"\0" * 128)
    ds.PatientName = f"Test^{patient_id}"
    ds.PatientID = patient_id
    ds.SOPInstanceUID = UID(f"1.2.3.{patient_id}")
    ds.Rows, ds.Columns = 224, 224
    ds.BitsAllocated = 8
    ds.PixelData = np.random.randint(0, 255, (224, 224), dtype=np.uint8).tobytes()
    ds.save_as(filename)
    return filename

async def main():
    print("--- 🚀 Starting Enterprise Phase 1 Testbed ---")
    
    # 1. Initialize DB Table
    print("Step 1: Initializing Async Database...")
    await init_db()

    # 2. Batch Ingestion (Async)
    print("Step 2: Batch Ingestion (Async)...")
    pipeline = DicomIngestionPipeline()
    
    # Create 5 dummy files
    files = [generate_dummy_dicom(f"test_{i}.dcm", str(i)) for i in range(5)]
    
    # Process them concurrently
    tasks = [pipeline.process_file(f) for f in files]
    results = await asyncio.gather(*tasks)
    
    valid_s3_keys = [r.split('/')[-1] for r in results if r]
    print(f"✅ Ingested {len(valid_s3_keys)} files to Object Store & Database.")

    # 3. Streaming Training
    print("Step 3: Training with Streaming Dataset...")
    
    # Initialize Dataset with keys only (Lazy Loading)
    dataset = AegisStreamingDataset(valid_s3_keys)
    loader = DataLoader(dataset, batch_size=2, shuffle=True)
    
    model = AegisMultimodalNet()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    criterion = torch.nn.BCELoss()

    model.train()
    for batch_idx, (imgs, txts, lbls) in enumerate(loader):
        optimizer.zero_grad()
        outputs = model(imgs, txts)
        loss = criterion(outputs, lbls)
        loss.backward()
        optimizer.step()
        print(f"   Batch {batch_idx+1} Loss: {loss.item():.4f}")

    print("✅ Phase 1 Optimization Complete: Async, Persistent, & Scalable.")

if __name__ == "__main__":
    asyncio.run(main())