"""
openFDA Client — Primary MOA Source
====================================

Fetches Structured Product Labels (SPL) from openFDA API.
This is the PRIMARY source for MOA data (most structured).

API: https://open.fda.gov/apis/drug/label/
"""

import requests
import time
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class OpenFDALabel:
    """
    Structured representation of an openFDA drug label.
    
    Contains MOA and pharmacology sections extracted from SPL.
    """
    set_id: str  # SPL document SET ID (unique identifier)
    openfda_application_number: Optional[str] = None
    
    # MOA & Pharmacology fields (what we care about)
    mechanism_of_action: Optional[List[str]] = None
    clinical_pharmacology: Optional[List[str]] = None
    pharmacodynamics: Optional[List[str]] = None
    pharmacokinetics: Optional[List[str]] = None
    
    # Metadata
    effective_time: Optional[str] = None  # Label version date
    brand_name: Optional[List[str]] = None
    generic_name: Optional[List[str]] = None
    
    # Raw data (for debugging)
    raw_data: Dict[str, Any] = field(default_factory=dict)
    
    def has_moa(self) -> bool:
        """Check if label has mechanism of action data."""
        return bool(self.mechanism_of_action and len(self.mechanism_of_action) > 0)
    
    def has_pharmacology(self) -> bool:
        """Check if label has any pharmacology data."""
        return any([
            self.clinical_pharmacology,
            self.pharmacodynamics,
            self.pharmacokinetics
        ])
    
    def get_moa_text(self) -> str:
        """Get concatenated MOA text."""
        if not self.mechanism_of_action:
            return ""
        return " ".join(self.mechanism_of_action)
    
    def get_clinical_pharm_text(self) -> str:
        """Get concatenated clinical pharmacology text."""
        if not self.clinical_pharmacology:
            return ""
        return " ".join(self.clinical_pharmacology)


class OpenFDAClient:
    """
    Client for openFDA Drug Label API.
    
    Handles:
    - RxNorm ID → SPL label lookup
    - Rate limiting (240 requests/minute for public API)
    - Retry logic with exponential backoff
    - Field extraction (MOA, pharmacology)
    """
    
    BASE_URL = "https://api.fda.gov/drug/label.json"
    RATE_LIMIT_PER_MINUTE = 240  # openFDA public limit
    
    def __init__(self, api_key: Optional[str] = None, timeout: int = 30):
        """
        Initialize openFDA client.
        
        Args:
            api_key: openFDA API key (optional, increases rate limit to 1000/min)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.timeout = timeout
        self.session = requests.Session()
        
        # Rate limiting state
        self._request_count = 0
        self._window_start = time.time()
    
    def _enforce_rate_limit(self):
        """Enforce rate limit (240 requests/minute or 1000 with API key)."""
        limit = 1000 if self.api_key else self.RATE_LIMIT_PER_MINUTE
        elapsed = time.time() - self._window_start
        
        if elapsed < 60:  # Within 1-minute window
            if self._request_count >= limit:
                sleep_time = 60 - elapsed
                print(f"Rate limit reached, sleeping {sleep_time:.2f}s")
                time.sleep(sleep_time)
                self._request_count = 0
                self._window_start = time.time()
        else:  # New window
            self._request_count = 0
            self._window_start = time.time()
        
        self._request_count += 1
    
    def _make_request(
        self,
        query: str,
        limit: int = 10,
        max_retries: int = 3
    ) -> Optional[Dict[str, Any]]:
        """
        Make API request with retry logic.
        
        Args:
            query: openFDA search query
            limit: Maximum results to return
            max_retries: Number of retry attempts
            
        Returns:
            JSON response dict or None on failure
        """
        params = {
            "search": query,
            "limit": limit
        }
        
        if self.api_key:
            params["api_key"] = self.api_key
        
        for attempt in range(max_retries):
            try:
                self._enforce_rate_limit()
                
                response = self.session.get(
                    self.BASE_URL,
                    params=params,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                
                elif response.status_code == 404:
                    # No results found
                    return None
                
                elif response.status_code == 429:
                    # Rate limited, exponential backoff
                    wait_time = (2 ** attempt) * 5
                    print(f"Rate limited (429), waiting {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                
                else:
                    print(f"openFDA API error {response.status_code}: {response.text}")
                    return None
                    
            except requests.exceptions.Timeout:
                print(f"Request timeout (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    
            except requests.exceptions.RequestException as e:
                print(f"Request error: {e}")
                return None
        
        return None
    
    def fetch_labels_by_generic_name(self, generic_name: str) -> List[OpenFDALabel]:
        """
        Fetch labels by generic drug name.
        
        Args:
            generic_name: INN/generic name (e.g., "metoprolol")
            
        Returns:
            List of OpenFDALabel objects
        """
        query = f'openfda.generic_name:"{generic_name}"'
        return self._fetch_and_parse(query)
    
    def fetch_labels_by_brand_name(self, brand_name: str) -> List[OpenFDALabel]:
        """
        Fetch labels by brand name.
        
        Args:
            brand_name: Brand name (e.g., "Lopressor")
            
        Returns:
            List of OpenFDALabel objects
        """
        query = f'openfda.brand_name:"{brand_name}"'
        return self._fetch_and_parse(query)
    
    def fetch_labels(self, rxnorm_id: str) -> List[OpenFDALabel]:
        """
        PRIMARY METHOD: Fetch labels by RxNorm ID.
        
        ⚠️  WARNING: This expects PRODUCT-level RxCUI, not ingredient-level.
        Use fetch_labels_by_product_rxcuis() for proper ingredient expansion.
        
        Args:
            rxnorm_id: Product-level RxCUI (e.g., "866435" for metoprolol tartrate 50mg)
            
        Returns:
            List of OpenFDALabel objects
        """
        query = f'openfda.rxcui:"{rxnorm_id}"'
        return self._fetch_and_parse(query)
    
    def fetch_labels_by_product_rxcuis(self, product_rxcuis: List[str]) -> List[OpenFDALabel]:
        """
        PHASE 2: Fetch labels using multiple product-level RxCUIs.
        
        This is the CORRECT way to query openFDA with ingredient-level data.
        
        Args:
            product_rxcuis: List of product RxCUIs from RxNorm expansion
            
        Returns:
            List of OpenFDALabel objects (deduplicated by SET ID)
        """
        if not product_rxcuis:
            return []
        
        all_labels = []
        seen_set_ids = set()
        
        # Query each product RxCUI (limit to first 10 to avoid excessive requests)
        for rxcui in product_rxcuis[:10]:
            labels = self.fetch_labels(rxcui)
            
            # Deduplicate by SET ID
            for label in labels:
                if label.set_id not in seen_set_ids:
                    all_labels.append(label)
                    seen_set_ids.add(label.set_id)
        
        return all_labels
    
    def _fetch_and_parse(self, query: str) -> List[OpenFDALabel]:
        """
        Internal method: fetch and parse labels.
        
        Args:
            query: openFDA search query
            
        Returns:
            List of parsed OpenFDALabel objects
        """
        response = self._make_request(query)
        
        if not response or "results" not in response:
            return []
        
        labels = []
        for result in response["results"]:
            label = self._parse_label(result)
            if label:
                labels.append(label)
        
        return labels
    
    def _parse_label(self, data: Dict[str, Any]) -> Optional[OpenFDALabel]:
        """
        Parse raw openFDA result into OpenFDALabel.
        
        Args:
            data: Raw JSON result from openFDA
            
        Returns:
            OpenFDALabel object or None if invalid
        """
        try:
            # Extract SET ID (required)
            set_id = data.get("set_id")
            if not set_id:
                return None
            
            # Extract openFDA metadata
            openfda = data.get("openfda", {})
            
            # Extract MOA and pharmacology sections
            label = OpenFDALabel(
                set_id=set_id,
                openfda_application_number=openfda.get("application_number", [None])[0],
                
                # Primary fields for Phase 2
                mechanism_of_action=data.get("mechanism_of_action"),
                clinical_pharmacology=data.get("clinical_pharmacology"),
                pharmacodynamics=data.get("pharmacodynamics"),
                pharmacokinetics=data.get("pharmacokinetics"),
                
                # Metadata
                effective_time=data.get("effective_time"),
                brand_name=openfda.get("brand_name"),
                generic_name=openfda.get("generic_name"),
                
                raw_data=data
            )
            
            return label
            
        except Exception as e:
            print(f"Error parsing label: {e}")
            return None


# Singleton pattern
_client: Optional[OpenFDAClient] = None

def get_openfda_client(api_key: Optional[str] = None) -> OpenFDAClient:
    """Get singleton openFDA client instance."""
    global _client
    if _client is None:
        _client = OpenFDAClient(api_key=api_key)
    return _client
