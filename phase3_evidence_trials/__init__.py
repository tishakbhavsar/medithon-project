"""
Phase 3: Evidence & Trials Layer

MANDATORY RULES:
1. ONLY facts, NO interpretations
2. ONLY two data sources: ClinicalTrials.gov and PubMed
3. Store measurements, NOT conclusions
4. Full provenance tracking (NCT ID, PMID)

Components:
- clinicaltrials_client: ClinicalTrials.gov API integration
- pubmed_client: PubMed Entrez API integration
- trials_ingestion_service: Orchestration and entity creation

Forbidden Content:
❌ "Drug A is better than Drug B"
❌ "Preferred treatment"
❌ "Superior efficacy"
❌ Any ranking or recommendation

Allowed Content:
✅ p-values
✅ endpoints (e.g., "Reduction in systolic BP")
✅ measured values (e.g., "-12.4 mmHg")
✅ confidence intervals
"""

from ontology.entities import ClinicalTrial, TrialOutcome, EvidenceStatement
from phase3_evidence_trials.clinicaltrials_client import (
    ClinicalTrialsClient,
    ClinicalTrialsSearchResult,
    search_trials_for_drug
)
from phase3_evidence_trials.pubmed_client import (
    PubMedClient,
    PubMedArticle,
    find_rct_evidence,
    find_meta_analysis_evidence
)
from phase3_evidence_trials.trials_ingestion_service import (
    TrialsIngestionService,
    TrialsIngestionResult,
    ingest_drug,
    ingest_trial
)

__all__ = [
    # Entities
    'ClinicalTrial',
    'TrialOutcome',
    'EvidenceStatement',
    
    # ClinicalTrials.gov
    'ClinicalTrialsClient',
    'ClinicalTrialsSearchResult',
    'search_trials_for_drug',
    
    # PubMed
    'PubMedClient',
    'PubMedArticle',
    'find_rct_evidence',
    'find_meta_analysis_evidence',
    
    # Ingestion Service
    'TrialsIngestionService',
    'TrialsIngestionResult',
    'ingest_drug',
    'ingest_trial'
]
