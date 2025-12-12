import re
import pydicom
import hashlib
from aegis_core.config.settings import settings
from aegis_core.config.logging_config import logger

class PrivacyEngine:
    """
    Enterprise Privacy Guard.
    Enforces de-identification policies defined in settings.
    """
    
    def __init__(self):
        # Compiled regex for performance
        self.scrub_patterns = [
            (re.compile(r'\b\d{3}-\d{2}-\d{4}\b'), '[SSN_REDACTED]'),
            (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'), '[EMAIL_REDACTED]'),
            (re.compile(r'(?i)(Mr|Ms|Dr)\.?\s+[A-Z][a-z]+'), '[NAME_REDACTED]')
        ]

    def scrub_text(self, text: str) -> str:
        if not text: 
            return ""
        scrubbed_text = text
        for pattern, replacement in self.scrub_patterns:
            scrubbed_text = pattern.sub(replacement, scrubbed_text)
        return scrubbed_text

    def anonymize_dicom(self, dataset: pydicom.dataset.FileDataset) -> pydicom.dataset.FileDataset:
        """
        Removes PII tags. 
        Returns a DEEP COPY to avoid mutating original data in memory.
        """
        try:
            clean_ds = dataset.copy()
            
            # Generate a consistent hash for the Patient ID (Pseudonymization)
            original_id = getattr(clean_ds, 'PatientID', 'UNKNOWN')
            pseudo_id = hashlib.sha256(original_id.encode()).hexdigest()[:12]
            
            clean_ds.PatientID = f"ANON_{pseudo_id}"
            
            for tag in settings.PII_TAGS_TO_REMOVE:
                if hasattr(clean_ds, tag):
                    # For dates, clear them; for strings, empty them
                    vr = clean_ds.data_element(tag).VR
                    if vr in ['DA', 'DT']: 
                        clean_ds.data_element(tag).value = "19000101"
                    else:
                        clean_ds.data_element(tag).value = ""
            
            return clean_ds
        except Exception as e:
            logger.error(f"Anonymization failed: {e}")
            raise ValueError("Failed to anonymize DICOM dataset")