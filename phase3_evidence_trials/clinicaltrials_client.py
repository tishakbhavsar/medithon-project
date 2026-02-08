"""
ClinicalTrials.gov API Client

API Documentation: https://clinicaltrials.gov/api/v2/

MANDATORY RULES:
- Extract ONLY factual data (phase, population, condition, outcomes)
- NO interpretations or conclusions
- Full NCT ID provenance
- Handle API rate limiting (1000 requests/day)

Example query:
  GET https://clinicaltrials.gov/api/v2/studies?query.term=metoprolol&format=json
"""

import requests
import time
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ontology.entities import ClinicalTrial, TrialOutcome


@dataclass
class ClinicalTrialsSearchResult:
    """Result from a ClinicalTrials.gov search"""
    nct_id: str
    title: str
    phase: Optional[str]
    status: Optional[str]
    condition: Optional[str]
    brief_summary: Optional[str]


class ClinicalTrialsClient:
    """
    Client for ClinicalTrials.gov API v2.
    
    Features:
    - Search trials by drug name
    - Retrieve full trial details
    - Extract outcomes/endpoints
    - Rate limiting compliance
    
    Usage:
        client = ClinicalTrialsClient()
        trials = client.search_by_drug("metoprolol")
        full_trial = client.get_trial_details("NCT01234567")
    """
    
    BASE_URL = "https://clinicaltrials.gov/api/v2"
    
    def __init__(self, rate_limit_delay: float = 1.0):
        """
        Initialize client with rate limiting.
        
        Args:
            rate_limit_delay: Seconds to wait between API calls (default 1.0)
        """
        self.rate_limit_delay = rate_limit_delay
        self.last_request_time = 0.0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'MediThon26-Evidence-Trials/1.0'
        })
    
    def _rate_limit(self):
        """Enforce rate limiting between requests"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - time_since_last)
        
        self.last_request_time = time.time()
    
    def search_by_drug(self, drug_name: str, max_results: int = 50) -> List[ClinicalTrialsSearchResult]:
        """
        Search for clinical trials involving a specific drug.
        
        Args:
            drug_name: Drug name to search for (e.g., "metoprolol")
            max_results: Maximum number of results to return
            
        Returns:
            List of search results with basic trial info
        """
        self._rate_limit()
        
        url = f"{self.BASE_URL}/studies"
        params = {
            'query.term': drug_name,
            'format': 'json',
            'pageSize': min(max_results, 100),  # API max is 100
            'fields': 'NCTId,BriefTitle,Phase,OverallStatus,Condition'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            studies = data.get('studies', [])
            
            results = []
            for study in studies[:max_results]:
                protocol = study.get('protocolSection', {})
                id_module = protocol.get('identificationModule', {})
                status_module = protocol.get('statusModule', {})
                design_module = protocol.get('designModule', {})
                conditions_module = protocol.get('conditionsModule', {})
                
                nct_id = id_module.get('nctId', '')
                if not nct_id:
                    continue
                
                result = ClinicalTrialsSearchResult(
                    nct_id=nct_id,
                    title=id_module.get('briefTitle', 'No title'),
                    phase=self._extract_phase(design_module.get('phases', [])),
                    status=status_module.get('overallStatus', 'Unknown'),
                    condition=self._extract_condition(conditions_module.get('conditions', [])),
                    brief_summary=protocol.get('descriptionModule', {}).get('briefSummary', None)
                )
                
                results.append(result)
            
            return results
            
        except Exception as e:
            print(f"Error searching ClinicalTrials.gov: {e}")
            return []
    
    def get_trial_details(self, nct_id: str) -> Optional[ClinicalTrial]:
        """
        Get full details for a specific trial.
        
        Args:
            nct_id: NCT identifier (e.g., "NCT01234567")
            
        Returns:
            ClinicalTrial entity with full details, or None if not found
        """
        self._rate_limit()
        
        url = f"{self.BASE_URL}/studies/{nct_id}"
        params = {'format': 'json'}
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            study = data.get('protocolSection', {})
            
            # Extract modules
            id_module = study.get('identificationModule', {})
            status_module = study.get('statusModule', {})
            design_module = study.get('designModule', {})
            conditions_module = study.get('conditionsModule', {})
            sponsor_module = study.get('sponsorCollaboratorsModule', {})
            
            # Build ClinicalTrial entity
            trial = ClinicalTrial(
                nct_id=nct_id,
                title=id_module.get('briefTitle', 'No title'),
                phase=self._extract_phase(design_module.get('phases', [])),
                population=self._extract_population(study),
                condition=self._extract_condition(conditions_module.get('conditions', [])),
                status=status_module.get('overallStatus', 'Unknown'),
                start_date=self._format_date(status_module.get('startDateStruct', {})),
                completion_date=self._format_date(status_module.get('completionDateStruct', {})),
                sponsor=sponsor_module.get('leadSponsor', {}).get('name', None),
                metadata={
                    'description': study.get('descriptionModule', {}).get('briefSummary', None),
                    'interventions': design_module.get('interventions', []),
                    'enrollment': status_module.get('enrollmentInfo', {})
                }
            )
            
            return trial
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching trial {nct_id}: {e}")
            return None
    
    def extract_outcomes(self, nct_id: str) -> List[TrialOutcome]:
        """
        Extract measured outcomes from a trial.
        
        IMPORTANT: Returns ONLY measured values, NO interpretations.
        
        Args:
            nct_id: NCT identifier
            
        Returns:
            List of TrialOutcome entities with measurements
        """
        self._rate_limit()
        
        url = f"{self.BASE_URL}/studies/{nct_id}"
        params = {'format': 'json', 'fields': 'ResultsSection'}
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            results = data.get('resultsSection', {})
            outcome_measures = results.get('outcomeMeasuresModule', {}).get('outcomeMeasures', [])
            
            outcomes = []
            
            for measure in outcome_measures:
                title = measure.get('title', 'Unknown endpoint')
                description = measure.get('description', '')
                
                # Extract measurements from groups
                groups = measure.get('groups', [])
                classes = measure.get('classes', [])
                
                for cls in classes:
                    for category in cls.get('categories', []):
                        for measurement in category.get('measurements', []):
                            group_id = measurement.get('groupId', '')
                            value = measurement.get('value', '')
                            
                            # Find group details
                            group_info = next((g for g in groups if g.get('id') == group_id), {})
                            arm_name = group_info.get('title', 'Unknown arm')
                            
                            # Create outcome (FACTUAL ONLY)
                            outcome = TrialOutcome(
                                outcome_id=TrialOutcome.generate_id(nct_id, title, value),
                                trial_nct_id=nct_id,
                                endpoint=title,
                                value=value,
                                p_value=self._extract_p_value(measurement),
                                confidence_interval=self._extract_ci(measurement),
                                sample_size=None,  # Would need to parse from results
                                arm_name=arm_name,
                                metadata={'description': description}
                            )
                            
                            outcomes.append(outcome)
            
            return outcomes
            
        except requests.exceptions.RequestException as e:
            print(f"Error extracting outcomes for {nct_id}: {e}")
            return []
    
    # ==================== Helper Methods ====================
    
    def _extract_phase(self, phases: List[str]) -> Optional[str]:
        """Extract phase from list (e.g., ['PHASE3'] -> 'Phase 3')"""
        if not phases:
            return None
        
        phase_str = phases[0].upper()
        
        # Normalize phase format
        if 'EARLY_PHASE1' in phase_str:
            return 'Phase 1'  # Treat early phase 1 as phase 1
        elif 'PHASE1' in phase_str:
            return 'Phase 1'
        elif 'PHASE2' in phase_str:
            return 'Phase 2'
        elif 'PHASE3' in phase_str:
            return 'Phase 3'
        elif 'PHASE4' in phase_str:
            return 'Phase 4'
        else:
            return phase_str.capitalize()
    
    def _extract_condition(self, conditions: List[str]) -> Optional[str]:
        """Extract primary condition"""
        if not conditions:
            return None
        return conditions[0]  # Take first condition as primary
    
    def _extract_population(self, study: Dict[str, Any]) -> Optional[str]:
        """Extract population description from eligibility criteria"""
        protocol = study.get('protocolSection', {})
        eligibility = protocol.get('eligibilityModule', {})
        criteria = eligibility.get('eligibilityCriteria', '')
        
        # Return first 200 chars of criteria if present
        if criteria:
            return criteria[:200] + ('...' if len(criteria) > 200 else '')
        
        # Otherwise build from structured fields
        sex = eligibility.get('sex', 'ALL')
        min_age = eligibility.get('minimumAge', '')
        max_age = eligibility.get('maximumAge', '')
        
        # Build concise description
        parts = []
        if sex != 'ALL':
            parts.append(sex.capitalize())
        if min_age or max_age:
            age_str = f"Ages {min_age or '0'} to {max_age or '100+'}"
            parts.append(age_str)
        
        return ', '.join(parts) if parts else None
    
    def _format_date(self, date_struct: Dict[str, Any]) -> Optional[str]:
        """Format date from API structure to ISO format"""
        if not date_struct:
            return None
        
        date_str = date_struct.get('date', '')
        if date_str:
            # API returns "YYYY-MM-DD" format
            return date_str
        
        return None
    
    def _extract_p_value(self, measurement: Dict[str, Any]) -> Optional[float]:
        """Extract p-value if present"""
        # P-values are sometimes in 'param' field
        param = measurement.get('param', '')
        if 'p' in param.lower():
            try:
                # Try to parse p-value
                # Format varies: "p=0.03", "P < 0.05", etc.
                import re
                match = re.search(r'p[=<>]\s*([0-9.]+)', param, re.IGNORECASE)
                if match:
                    return float(match.group(1))
            except:
                pass
        return None
    
    def _extract_ci(self, measurement: Dict[str, Any]) -> Optional[str]:
        """Extract confidence interval if present"""
        spread = measurement.get('spread', '')
        dispersion = measurement.get('dispersionType', '')
        
        if spread and dispersion:
            return f"{dispersion}: {spread}"
        
        return None


# ==================== Convenience Functions ====================

def search_trials_for_drug(drug_name: str, max_results: int = 20) -> List[ClinicalTrial]:
    """
    Convenience function to search and get full trial details.
    
    Args:
        drug_name: Drug name to search for
        max_results: Maximum number of trials to return
        
    Returns:
        List of ClinicalTrial entities
    """
    client = ClinicalTrialsClient()
    
    # Search for trials
    search_results = client.search_by_drug(drug_name, max_results)
    
    # Get full details for each
    trials = []
    for result in search_results:
        trial = client.get_trial_details(result.nct_id)
        if trial:
            trials.append(trial)
    
    return trials
