"""
Trials Ingestion Service

Orchestrates ClinicalTrials.gov and PubMed APIs to build comprehensive trial evidence.

MANDATORY RULES:
1. ONLY facts from ClinicalTrials.gov and PubMed
2. NO interpretations or rankings
3. Link trials to drugs via RxCUI
4. Full provenance (NCT IDs, PMIDs)
5. Store measurements, NOT conclusions

Example:
    service = TrialsIngestionService()
    result = service.ingest_drug_trials("metoprolol", "6918")
    print(f"Found {len(result.trials)} trials, {len(result.outcomes)} outcomes")
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ontology.entities import ClinicalTrial, TrialOutcome, EvidenceStatement
from phase3_evidence_trials.clinicaltrials_client import ClinicalTrialsClient, search_trials_for_drug
from phase3_evidence_trials.pubmed_client import PubMedClient, find_rct_evidence, find_meta_analysis_evidence


@dataclass
class TrialsIngestionResult:
    """Result of ingesting trials for a drug"""
    drug_name: str
    drug_rxcui: str
    trials: List[ClinicalTrial]
    outcomes: List[TrialOutcome]
    evidence_statements: List[EvidenceStatement]
    
    def summary(self) -> Dict[str, Any]:
        """Get summary statistics"""
        return {
            'drug_name': self.drug_name,
            'drug_rxcui': self.drug_rxcui,
            'total_trials': len(self.trials),
            'total_outcomes': len(self.outcomes),
            'total_evidence_statements': len(self.evidence_statements),
            'trials_by_phase': self._count_by_phase(),
            'evidence_by_type': self._count_evidence_types()
        }
    
    def _count_by_phase(self) -> Dict[str, int]:
        """Count trials by phase"""
        counts = {}
        for trial in self.trials:
            phase = trial.phase or "Unknown"
            counts[phase] = counts.get(phase, 0) + 1
        return counts
    
    def _count_evidence_types(self) -> Dict[str, int]:
        """Count evidence statements by type"""
        counts = {}
        for stmt in self.evidence_statements:
            source_type = stmt.source_type or "unknown"
            counts[source_type] = counts.get(source_type, 0) + 1
        return counts


class TrialsIngestionService:
    """
    Service to orchestrate trial data ingestion from multiple sources.
    
    Features:
    - ClinicalTrials.gov search and outcome extraction
    - PubMed RCT and meta-analysis search
    - Full provenance tracking
    - Fact-only enforcement
    
    Usage:
        service = TrialsIngestionService()
        result = service.ingest_drug_trials("metoprolol", "6918", max_trials=20)
        
        for trial in result.trials:
            print(f"{trial.nct_id}: {trial.title}")
        
        for outcome in result.outcomes:
            print(f"  {outcome.endpoint}: {outcome.value} (p={outcome.p_value})")
    """
    
    def __init__(self, ct_client: Optional[ClinicalTrialsClient] = None,
                 pubmed_client: Optional[PubMedClient] = None):
        """
        Initialize service with optional custom clients.
        
        Args:
            ct_client: ClinicalTrials.gov client (creates default if None)
            pubmed_client: PubMed client (creates default if None)
        """
        self.ct_client = ct_client or ClinicalTrialsClient()
        self.pubmed_client = pubmed_client or PubMedClient()
    
    def ingest_drug_trials(self, drug_name: str, drug_rxcui: str,
                          max_trials: int = 50,
                          max_rcts: int = 10,
                          max_meta_analyses: int = 5,
                          include_outcomes: bool = True) -> TrialsIngestionResult:
        """
        Ingest all trial data for a drug from both sources.
        
        Args:
            drug_name: Drug name for search
            drug_rxcui: RxCUI for entity linking
            max_trials: Maximum ClinicalTrials.gov results
            max_rcts: Maximum PubMed RCTs
            max_meta_analyses: Maximum PubMed meta-analyses
            include_outcomes: Whether to extract trial outcomes
            
        Returns:
            TrialsIngestionResult with all collected data
        """
        trials = []
        outcomes = []
        evidence_statements = []
        
        # ========== ClinicalTrials.gov ==========
        print(f"Searching ClinicalTrials.gov for '{drug_name}'...")
        ct_search_results = self.ct_client.search_by_drug(drug_name, max_results=max_trials)
        print(f"Found {len(ct_search_results)} trials")
        
        for search_result in ct_search_results:
            # Get full trial details
            trial = self.ct_client.get_trial_details(search_result.nct_id)
            if trial:
                trials.append(trial)
                
                # Extract outcomes if requested
                if include_outcomes:
                    trial_outcomes = self.ct_client.extract_outcomes(search_result.nct_id)
                    outcomes.extend(trial_outcomes)
        
        # ========== PubMed RCTs ==========
        if max_rcts > 0:
            print(f"Searching PubMed for RCTs about '{drug_name}'...")
            rct_statements = find_rct_evidence(drug_name, drug_rxcui, max_results=max_rcts)
            print(f"Found {len(rct_statements)} RCT evidence statements")
            evidence_statements.extend(rct_statements)
        
        # ========== PubMed Meta-Analyses ==========
        if max_meta_analyses > 0:
            print(f"Searching PubMed for meta-analyses about '{drug_name}'...")
            meta_statements = find_meta_analysis_evidence(drug_name, drug_rxcui, max_results=max_meta_analyses)
            print(f"Found {len(meta_statements)} meta-analysis evidence statements")
            evidence_statements.extend(meta_statements)
        
        # Build result
        result = TrialsIngestionResult(
            drug_name=drug_name,
            drug_rxcui=drug_rxcui,
            trials=trials,
            outcomes=outcomes,
            evidence_statements=evidence_statements
        )
        
        print("\n" + "="*60)
        print("INGESTION COMPLETE")
        print("="*60)
        print(f"Trials: {len(trials)}")
        print(f"Outcomes: {len(outcomes)}")
        print(f"Evidence Statements: {len(evidence_statements)}")
        print("="*60 + "\n")
        
        return result
    
    def ingest_specific_trial(self, nct_id: str, include_outcomes: bool = True) -> Optional[ClinicalTrial]:
        """
        Ingest a specific trial by NCT ID.
        
        Args:
            nct_id: ClinicalTrials.gov NCT ID
            include_outcomes: Whether to extract outcomes
            
        Returns:
            ClinicalTrial with outcomes attached to metadata
        """
        print(f"Fetching trial {nct_id}...")
        
        trial = self.ct_client.get_trial_details(nct_id)
        
        if not trial:
            print(f"Trial {nct_id} not found")
            return None
        
        if include_outcomes:
            outcomes = self.ct_client.extract_outcomes(nct_id)
            print(f"Extracted {len(outcomes)} outcomes")
            
            # Attach outcomes to trial metadata
            if 'outcomes' not in trial.metadata:
                trial.metadata['outcomes'] = []
            trial.metadata['outcomes'].extend([
                {
                    'outcome_id': o.outcome_id,
                    'endpoint': o.endpoint,
                    'value': o.value,
                    'p_value': o.p_value,
                    'confidence_interval': o.confidence_interval
                }
                for o in outcomes
            ])
        
        return trial
    
    def validate_no_interpretations(self, result: TrialsIngestionResult) -> Dict[str, List[str]]:
        """
        Validate that no interpretations exist in the data.
        
        Checks for forbidden phrases:
        - "better than"
        - "superior"
        - "preferred"
        - "more effective"
        
        Args:
            result: Ingestion result to validate
            
        Returns:
            Dictionary of violations by entity type
        """
        forbidden_phrases = [
            "better than",
            "superior",
            "preferred",
            "more effective",
            "recommended",
            "first-line",
            "best"
        ]
        
        violations = {
            'trials': [],
            'outcomes': [],
            'evidence': []
        }
        
        # Check trials
        for trial in result.trials:
            for phrase in forbidden_phrases:
                if phrase.lower() in str(trial.title).lower():
                    violations['trials'].append(f"{trial.nct_id}: '{phrase}' in title")
        
        # Check outcomes
        for outcome in result.outcomes:
            for phrase in forbidden_phrases:
                if phrase.lower() in str(outcome.endpoint).lower():
                    violations['outcomes'].append(f"{outcome.outcome_id}: '{phrase}' in endpoint")
        
        # Check evidence statements
        for stmt in result.evidence_statements:
            for phrase in forbidden_phrases:
                if phrase.lower() in str(stmt.description).lower():
                    violations['evidence'].append(f"{stmt.statement_id}: '{phrase}' in description")
        
        return violations


# ==================== Convenience Functions ====================

def ingest_drug(drug_name: str, drug_rxcui: str, max_trials: int = 50) -> TrialsIngestionResult:
    """
    Quick function to ingest all trial data for a drug.
    
    Args:
        drug_name: Drug name
        drug_rxcui: RxCUI
        max_trials: Maximum trials to fetch
        
    Returns:
        TrialsIngestionResult
    """
    service = TrialsIngestionService()
    return service.ingest_drug_trials(drug_name, drug_rxcui, max_trials=max_trials)


def ingest_trial(nct_id: str) -> Optional[ClinicalTrial]:
    """
    Quick function to ingest a specific trial.
    
    Args:
        nct_id: ClinicalTrials.gov NCT ID
        
    Returns:
        ClinicalTrial with outcomes
    """
    service = TrialsIngestionService()
    return service.ingest_specific_trial(nct_id)
