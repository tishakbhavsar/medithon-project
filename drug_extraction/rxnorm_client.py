"""
RxNorm API Client - Knowledge Graph Mapping (Tier 3)
=====================================================
Integrates with NIH's RxNav API to normalize drug names and retrieve
standardized identifiers (RxCUI) for downstream processing.

API Documentation: https://rxnav.nlm.nih.gov/
"""

import requests
from typing import Optional, Dict, List
from dataclasses import dataclass
import time
from functools import lru_cache


@dataclass
class RxNormConcept:
    """Structured representation of an RxNorm drug concept."""
    rxcui: str
    name: str
    synonym: str
    tty: str  # Term Type (e.g., 'BN' = Brand Name, 'IN' = Ingredient)
    language: str = "ENG"
    
    def is_brand(self) -> bool:
        """Check if this is a brand name (vs generic)."""
        return self.tty in ['BN', 'SBD', 'BPCK']
    
    def is_ingredient(self) -> bool:
        """Check if this is an active ingredient."""
        return self.tty in ['IN', 'MIN', 'PIN']


@dataclass
class DrugNormalizationResult:
    """Complete normalization result with relationships."""
    rxcui: str
    normalized_name: str
    brand_name: Optional[str] = None
    generic_name: Optional[str] = None
    ingredients: List[str] = None
    dose_forms: List[str] = None
    strength: Optional[str] = None
    
    def __post_init__(self):
        if self.ingredients is None:
            self.ingredients = []
        if self.dose_forms is None:
            self.dose_forms = []


class RxNormClient:
    """
    Client for interacting with the RxNav REST API.
    
    This implements Tier 3 of the extraction pipeline, providing:
    - Drug name normalization
    - RxCUI retrieval
    - Brand <-> Generic mapping
    - Ingredient extraction
    """
    
    BASE_URL = "https://rxnav.nlm.nih.gov/REST"
    
    def __init__(self, timeout: int = 10, max_retries: int = 3):
        """
        Initialize RxNorm API client.
        
        Args:
            timeout: Request timeout in seconds
            max_retries: Number of retry attempts for failed requests
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update({'Accept': 'application/json'})
    
    @lru_cache(maxsize=1000)
    def approximate_match(self, term: str, max_entries: int = 5) -> List[RxNormConcept]:
        """
        Find approximate matches for a drug name (handles misspellings).
        
        This is critical for handling HCP typos like "Abaticept" -> "Abatacept"
        
        Args:
            term: Drug name to search for
            max_entries: Maximum number of results to return
        
        Returns:
            List of RxNormConcept objects ranked by relevance
        """
        endpoint = f"{self.BASE_URL}/approximateTerm.json"
        params = {
            'term': term,
            'maxEntries': max_entries
        }
        
        data = self._make_request(endpoint, params)
        
        if not data or 'approximateGroup' not in data:
            return []
        
        # Parse candidates
        concepts = []
        candidate_group = data['approximateGroup'].get('candidate', [])
        
        for candidate in candidate_group:
            concepts.append(RxNormConcept(
                rxcui=candidate['rxcui'],
                name=candidate['name'],
                synonym=candidate.get('synonym', candidate['name']),
                tty=candidate.get('rank', 'UNKNOWN')
            ))
        
        return concepts
    
    @lru_cache(maxsize=1000)
    def get_rxcui(self, drug_name: str) -> Optional[str]:
        """
        Get the RxCUI for an exact drug name match.
        
        Args:
            drug_name: Exact drug name
        
        Returns:
            RxCUI string or None if not found
        """
        endpoint = f"{self.BASE_URL}/rxcui.json"
        params = {'name': drug_name}
        
        data = self._make_request(endpoint, params)
        
        if data and 'idGroup' in data and 'rxnormId' in data['idGroup']:
            ids = data['idGroup']['rxnormId']
            return ids[0] if isinstance(ids, list) else ids
        
        return None
    
    def normalize_drug(self, raw_mention: str) -> Optional[DrugNormalizationResult]:
        """
        Complete normalization: from raw text to structured drug info.
        
        This orchestrates multiple API calls to build a complete picture:
        1. Find RxCUI (with fuzzy matching)
        2. Get generic/brand names
        3. Extract ingredients
        
        Args:
            raw_mention: Drug name as mentioned by HCP
        
        Returns:
            DrugNormalizationResult with all available information
        """
        # Step 1: Get RxCUI (try exact first, then approximate)
        rxcui = self.get_rxcui(raw_mention)
        
        if not rxcui:
            # Fallback to fuzzy matching
            concepts = self.approximate_match(raw_mention, max_entries=1)
            if not concepts:
                return None
            rxcui = concepts[0].rxcui
        
        # Step 2: Get all related names
        result = DrugNormalizationResult(
            rxcui=rxcui,
            normalized_name=raw_mention
        )
        
        # Get drug properties
        properties = self._get_drug_properties(rxcui)
        if properties:
            result.normalized_name = properties.get('name', raw_mention)
        
        # Step 3: Map to generic and brand names
        related = self._get_related_drugs(rxcui)
        if related:
            result.brand_name = related.get('brand_name')
            result.generic_name = related.get('generic_name')
            result.ingredients = related.get('ingredients', [])
        
        return result
    
    def _get_drug_properties(self, rxcui: str) -> Optional[Dict]:
        """
        Get drug properties for a given RxCUI.
        
        Args:
            rxcui: RxNorm Concept Unique Identifier
        
        Returns:
            Dictionary with drug properties
        """
        endpoint = f"{self.BASE_URL}/rxcui/{rxcui}/properties.json"
        data = self._make_request(endpoint)
        
        if data and 'properties' in data:
            return data['properties']
        return None
    
    def _get_related_drugs(self, rxcui: str) -> Optional[Dict]:
        """
        Get brand/generic relationships for an RxCUI.
        
        Args:
            rxcui: RxNorm Concept Unique Identifier
        
        Returns:
            Dictionary with related drug names
        """
        endpoint = f"{self.BASE_URL}/rxcui/{rxcui}/related.json"
        # Use list format to avoid URL encoding issues with + delimiter
        params = {'tty': ['BN', 'IN', 'SCD', 'SBD']}  # Brand, Ingredient, Clinical Drug
        
        data = self._make_request(endpoint, params)
        
        if not data or 'relatedGroup' not in data:
            return None
        
        related = {
            'brand_name': None,
            'generic_name': None,
            'ingredients': []
        }
        
        concept_group = data['relatedGroup'].get('conceptGroup', [])
        
        for group in concept_group:
            tty = group.get('tty')
            concepts = group.get('conceptProperties', [])
            
            if not concepts:
                continue
            
            if tty == 'BN':  # Brand Name
                related['brand_name'] = concepts[0]['name']
            elif tty == 'IN':  # Ingredient
                related['ingredients'] = [c['name'] for c in concepts]
                if not related['generic_name'] and concepts:
                    related['generic_name'] = concepts[0]['name']
            elif tty in ['SCD', 'SBD'] and not related['generic_name']:
                related['generic_name'] = concepts[0]['name']
        
        return related
    
    def get_ndc_codes(self, rxcui: str) -> List[str]:
        """
        Get National Drug Codes (NDC) for an RxCUI.
        
        Useful for Part B billing and reimbursement lookups.
        
        Args:
            rxcui: RxNorm Concept Unique Identifier
        
        Returns:
            List of NDC codes
        """
        endpoint = f"{self.BASE_URL}/rxcui/{rxcui}/ndcs.json"
        data = self._make_request(endpoint)
        
        if data and 'ndcGroup' in data and 'ndcList' in data['ndcGroup']:
            ndc_list = data['ndcGroup']['ndcList'].get('ndc', [])
            return ndc_list if isinstance(ndc_list, list) else [ndc_list]
        
        return []
    
    def find_interactions(self, rxcui_list: List[str]) -> Optional[Dict]:
        """
        Check for drug-drug interactions between multiple RxCUIs.
        
        Args:
            rxcui_list: List of RxCUIs to check
        
        Returns:
            Dictionary with interaction information
        """
        if len(rxcui_list) < 2:
            return None
        
        endpoint = f"{self.BASE_URL}/interaction/list.json"
        params = {'rxcuis': '+'.join(rxcui_list)}
        
        data = self._make_request(endpoint, params)
        
        if data and 'fullInteractionTypeGroup' in data:
            return data['fullInteractionTypeGroup']
        
        return None
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        Make HTTP request with retry logic and error handling.
        
        Args:
            endpoint: Full API endpoint URL
            params: Query parameters
        
        Returns:
            Parsed JSON response or None on failure
        """
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    endpoint,
                    params=params,
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
            
            except requests.exceptions.Timeout:
                if attempt == self.max_retries - 1:
                    print(f"Request timed out after {self.max_retries} attempts")
                    return None
                time.sleep(1 * (attempt + 1))  # Exponential backoff
            
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 404:
                    return None  # Not found is not an error
                print(f"HTTP error: {e}")
                return None
            
            except requests.exceptions.RequestException as e:
                print(f"Request failed: {e}")
                return None
        
        return None
    
    def batch_normalize(self, drug_names: List[str]) -> Dict[str, Optional[DrugNormalizationResult]]:
        """
        Normalize multiple drug names efficiently.
        
        Args:
            drug_names: List of drug names to normalize
        
        Returns:
            Dictionary mapping input names to normalization results
        """
        results = {}
        
        for name in drug_names:
            results[name] = self.normalize_drug(name)
            # Be respectful to the API
            time.sleep(0.1)
        
        return results


# Convenience function for one-off normalization
def normalize_drug_name(drug_name: str) -> Optional[DrugNormalizationResult]:
    """
    Quick normalization without creating a client instance.
    
    Args:
        drug_name: Drug name to normalize
    
    Returns:
        DrugNormalizationResult or None
    """
    client = RxNormClient()
    return client.normalize_drug(drug_name)
