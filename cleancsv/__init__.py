"""CLEANCSV — From Messy Data to Meaningful Data.

Electromania AI Sprint | Problem Statement 08: Messy CSV Cleaner.
"""

from .models import ChangeRecord, CleaningConfig, CleaningResult, InspectionReport
from .inspector import inspect_csv, classify_columns, detect_encoding, detect_delimiter
from .pipeline import CleanCSVPipeline, clean_csv_file

__all__ = [
    "ChangeRecord",
    "CleaningConfig",
    "CleaningResult",
    "InspectionReport",
    "CleanCSVPipeline",
    "clean_csv_file",
    "inspect_csv",
    "classify_columns",
    "detect_encoding",
    "detect_delimiter",
]
__version__ = "1.0.0"
