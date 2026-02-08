"""
Phase 2 — MOA Ingestion Pipeline
=================================

Retrieves mechanism of action data from authoritative sources:
- openFDA (primary, structured)
- DailyMed (fallback, complete)
- PubMed (fallback, literature)

Priority: openFDA → DailyMed → PubMed
"""

from .openfda_client import OpenFDAClient, OpenFDALabel, get_openfda_client
from .dailymed_client import DailyMedClient, DailyMedSPL, get_dailymed_client
from .pubmed_client import PubMedClient, PubMedAbstract, get_pubmed_client
from .ingestion_service import (
    PharmacologyIngestionService,
    IngestionResult,
    get_ingestion_service
)
from .target_extraction import (
    TargetExtractor,
    TargetExtraction,
    RegexTargetExtractor,
    get_target_extractor,
    MIN_EXTRACTION_CONFIDENCE
)
from .pathway_extraction import (
    PathwayExtractor,
    PathwayExtraction,
    get_pathway_extractor,
    MIN_PATHWAY_CONFIDENCE
)
from .data_quality import (
    MOAFactCluster,
    cluster_moa_facts,
    deduplicate_moa_facts,
    detect_conflicts,
    merge_moa_facts,
    compute_text_similarity,
    get_fact_quality_score
)

__all__ = [
    "OpenFDAClient",
    "OpenFDALabel",
    "get_openfda_client",
    "DailyMedClient",
    "DailyMedSPL",
    "get_dailymed_client",
    "PubMedClient",
    "PubMedAbstract",
    "get_pubmed_client",
    "PharmacologyIngestionService",
    "IngestionResult",
    "get_ingestion_service",
    "TargetExtractor",
    "TargetExtraction",
    "RegexTargetExtractor",
    "get_target_extractor",
    "MIN_EXTRACTION_CONFIDENCE",
    "PathwayExtractor",
    "PathwayExtraction",
    "get_pathway_extractor",
    "MIN_PATHWAY_CONFIDENCE",
    "MOAFactCluster",
    "cluster_moa_facts",
    "deduplicate_moa_facts",
    "detect_conflicts",
    "merge_moa_facts",
    "compute_text_similarity",
    "get_fact_quality_score",
]

