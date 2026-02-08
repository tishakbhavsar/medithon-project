"""Data ingestion pipeline for Phase 4b"""

from .nlem_full_ingester import NLEMIngester
from .icmr_pdf_ingester import ICMRPDFIngester

__all__ = ["NLEMIngester", "ICMRPDFIngester"]
