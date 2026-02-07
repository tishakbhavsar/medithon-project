"""
Drug Extraction Pipeline - Package Initialization
==================================================
Three-tier drug name extraction system for digital medical representative.
"""

from .drug_extractor import DrugExtractor, DrugMention, extract_drugs
from .rxnorm_client import RxNormClient, RxNormConcept, DrugNormalizationResult, normalize_drug_name

__version__ = "1.0.0"
__all__ = [
    'DrugExtractor',
    'DrugMention',
    'extract_drugs',
    'RxNormClient',
    'RxNormConcept',
    'DrugNormalizationResult',
    'normalize_drug_name'
]
