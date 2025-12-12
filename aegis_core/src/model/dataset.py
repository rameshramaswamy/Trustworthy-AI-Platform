import os
import torch
import pydicom
import io
import numpy as np
from torch.utils.data import Dataset
from diskcache import Cache
from aegis_core.connectors.minio_client import ObjectStorageClient
from aegis_core.config.settings import settings

class AegisStreamingDataset(Dataset):
    def __init__(self, file_list, cache_dir="./.cache_data"):
        self.files = file_list
        self.storage = None
        
        # Enterprise Optimization: Disk Cache
        # Size limit: 10GB. Eviction policy: Least Recently Used (LRU)
        self.cache = Cache(cache_dir, size_limit=10 * 1024 * 1024 * 1024)

    def _get_storage(self):
        if self.storage is None:
            self.storage = ObjectStorageClient()
        return self.storage

    def __getitem__(self, idx):
        s3_key = self.files[idx]
        
        # 1. Check Cache First (Speed Optimization)
        if s3_key in self.cache:
            data = self.cache[s3_key]
        else:
            # 2. Miss: Fetch from MinIO
            client = self._get_storage()
            try:
                response = client.client.get_object(settings.MINIO_BUCKET_IMAGING, s3_key)
                data = response.read()
                response.close()
                # 3. Store in Cache for next Epoch
                self.cache[s3_key] = data
            except Exception as e:
                print(f"Error fetching {s3_key}: {e}")
                return self._empty_batch()

        # 4. Process Data (CPU Bound)
        # Optimization: You could also cache the PROCESSED numpy array 
        # to save CPU cycles on pydicom.dcmread
        try:
            ds = pydicom.dcmread(io.BytesIO(data))
            image = ds.pixel_array.astype(np.float32)
            
            # Normalize
            if np.max(image) > 0:
                image = image / np.max(image)
            
            # Tensor-fy
            image = torch.tensor(image).unsqueeze(0)
            image = torch.nn.functional.interpolate(image.unsqueeze(0), size=(224, 224)).squeeze(0)
            
            # Dummy labels
            dummy_text = torch.randint(0, 1000, (20,))
            label = torch.tensor([1.0])

            return image, dummy_text, label
            
        except Exception:
            return self._empty_batch()

    def _empty_batch(self):
        return torch.zeros((1, 224, 224)), torch.zeros((20,)), torch.zeros((1,))