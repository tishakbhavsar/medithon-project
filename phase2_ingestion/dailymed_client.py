"""
DailyMed Client — Fallback MOA Source
======================================

Fetches complete SPL XML from DailyMed.
Used when openFDA data is incomplete or missing.

API: https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm
"""

import requests
import time
import xml.etree.ElementTree as ET
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class DailyMedSPL:
    """
    Structured representation of a DailyMed SPL document.
    
    Contains full XML with MOA sections extracted.
    """
    set_id: str  # SPL SET ID (unique identifier)
    version: Optional[str] = None
    
    # MOA & Pharmacology sections (extracted from XML)
    mechanism_of_action: Optional[str] = None
    clinical_pharmacology: Optional[str] = None
    pharmacodynamics: Optional[str] = None
    pharmacokinetics: Optional[str] = None
    
    # Metadata
    title: Optional[str] = None
    effective_time: Optional[str] = None
    
    # Raw data
    raw_xml: Optional[str] = None
    
    def has_moa(self) -> bool:
        """Check if SPL has mechanism of action data."""
        return bool(self.mechanism_of_action)
    
    def has_pharmacology(self) -> bool:
        """Check if SPL has any pharmacology data."""
        return any([
            self.clinical_pharmacology,
            self.pharmacodynamics,
            self.pharmacokinetics
        ])
    
    def get_moa_text(self) -> str:
        """Get MOA text."""
        return self.mechanism_of_action or ""


class DailyMedClient:
    """
    Client for DailyMed REST API.
    
    Handles:
    - RxNorm ID → SPL SET ID lookup
    - SPL XML retrieval
    - XML parsing for MOA sections
    - Retry logic
    """
    
    BASE_URL = "https://dailymed.nlm.nih.gov/dailymed"
    
    # DailyMed API endpoints
    RXNORM_SETID_ENDPOINT = f"{BASE_URL}/services/v2/rxcuis.json"
    SPL_ENDPOINT = f"{BASE_URL}/services/v2/spls.json"
    
    def __init__(self, timeout: int = 30):
        """
        Initialize DailyMed client.
        
        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self.session = requests.Session()
    
    def _make_request(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        max_retries: int = 3
    ) -> Optional[Dict[str, Any]]:
        """
        Make API request with retry logic.
        
        Args:
            url: API endpoint URL
            params: Query parameters
            max_retries: Number of retry attempts
            
        Returns:
            JSON response dict or None on failure
        """
        for attempt in range(max_retries):
            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    return response.json()
                
                elif response.status_code == 404:
                    return None
                
                else:
                    print(f"DailyMed API error {response.status_code}: {response.text}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)
                    
            except requests.exceptions.Timeout:
                print(f"Request timeout (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    
            except requests.exceptions.RequestException as e:
                print(f"Request error: {e}")
                return None
        
        return None
    
    def fetch_spl(self, rxnorm_id: str, drug_name: Optional[str] = None) -> List[DailyMedSPL]:
        """
        PRIMARY METHOD: Fetch SPL documents by RxNorm ID with name fallback.
        
        Strategy:
        1. Try RxCUI → SET IDs lookup
        2. If empty, fallback to drug name search
        3. For each SET ID, fetch SPL metadata
        4. Parse MOA sections
        
        Args:
            rxnorm_id: RxCUI from RxNorm (e.g., "221124")
            drug_name: INN/generic name for fallback search (e.g., "metoprolol")
            
        Returns:
            List of DailyMedSPL objects
        """
        # Step 1: Get SET IDs for this RxCUI
        set_ids = self._get_set_ids_for_rxcui(rxnorm_id)
        
        # Step 2: Fallback to name search if RxCUI failed
        if not set_ids and drug_name:
            set_ids = self._get_set_ids_by_name(drug_name)
        
        if not set_ids:
            return []
        
        # Step 3: Fetch SPL data for each SET ID (limit to first 10)
        spls = []
        for set_id in set_ids[:10]:  # Limit to avoid excessive requests
            spl = self._fetch_spl_by_set_id(set_id)
            if spl:
                spls.append(spl)
        
        return spls
    
    def _get_set_ids_for_rxcui(self, rxcui: str) -> List[str]:
        """
        Get SPL SET IDs for a given RxCUI.
        
        Note: DailyMed rxcuis endpoint often returns empty setids for ingredient-level RxCUIs.
        
        Args:
            rxcui: RxNorm concept ID
            
        Returns:
            List of SET IDs
        """
        params = {"rxcuis": rxcui}
        response = self._make_request(self.RXNORM_SETID_ENDPOINT, params=params)
        
        if not response or "data" not in response:
            return []
        
        set_ids = []
        for item in response["data"]:
            setid = item.get("setid")
            if setid:  # Filter out None/empty values
                set_ids.append(setid)
        
        return set_ids
    
    def _get_set_ids_by_name(self, drug_name: str) -> List[str]:
        """
        Get SPL SET IDs by drug name search.
        
        This is a fallback when RxCUI lookup fails (common for ingredient-level RxCUIs).
        
        Args:
            drug_name: Generic drug name (e.g., "metoprolol")
            
        Returns:
            List of SET IDs
        """
        params = {"drug_name": drug_name}
        response = self._make_request(self.SPL_ENDPOINT, params=params)
        
        if not response or "data" not in response:
            return []
        
        set_ids = []
        for item in response["data"]:
            setid = item.get("setid")
            if setid:
                set_ids.append(setid)
        
        return set_ids
    
    def _fetch_spl_by_set_id(self, set_id: str) -> Optional[DailyMedSPL]:
        """
        Fetch SPL document by SET ID.
        
        Args:
            set_id: SPL SET ID
            
        Returns:
            DailyMedSPL object or None
        """
        params = {"setid": set_id}
        response = self._make_request(self.SPL_ENDPOINT, params=params)
        
        if not response or "data" not in response:
            return None
        
        # DailyMed returns array, take first result
        if len(response["data"]) == 0:
            return None
        
        data = response["data"][0]
        return self._parse_spl(data, set_id)
    
    def _parse_spl(self, data: Dict[str, Any], set_id: str) -> Optional[DailyMedSPL]:
        """
        Parse SPL metadata into DailyMedSPL object.
        
        Note: DailyMed v2 API returns JSON metadata, not full XML.
        For full XML parsing, would need to fetch from:
        https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{set_id}.xml
        
        Phase 2.0: Use JSON metadata only
        Phase 2.1: Add full XML parsing if needed
        
        Args:
            data: JSON response from DailyMed
            set_id: SPL SET ID
            
        Returns:
            DailyMedSPL object or None
        """
        try:
            spl = DailyMedSPL(
                set_id=set_id,
                version=data.get("version"),
                title=data.get("title"),
                effective_time=data.get("effective_time"),
                
                # Phase 2.0: DailyMed JSON doesn't include MOA text
                # Need to fetch full XML for this
                # For now, mark as available for later enrichment
                mechanism_of_action=None,
                clinical_pharmacology=None,
            )
            
            return spl
            
        except Exception as e:
            print(f"Error parsing SPL: {e}")
            return None
    
    def fetch_spl_xml(self, set_id: str) -> Optional[str]:
        """
        Fetch full SPL XML document.
        
        This is needed for complete MOA extraction.
        
        Args:
            set_id: SPL SET ID
            
        Returns:
            XML string or None
        """
        url = f"{self.BASE_URL}/services/v2/spls/{set_id}.xml"
        
        try:
            response = self.session.get(url, timeout=self.timeout)
            if response.status_code == 200:
                return response.text
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching XML: {e}")
            return None
    
    def parse_moa_from_xml(self, xml_content: str) -> Optional[str]:
        """
        Extract MOA section from SPL XML.
        
        SPL XML structure uses LOINC codes for sections:
        - 34090-1 = Clinical Pharmacology Section (parent)
          - 43679-0 = Mechanism of Action (subsection - THIS IS WHAT WE WANT)
        - 34091-9 = Clinical Pharmacology (alternative)
        
        Args:
            xml_content: Raw XML string
            
        Returns:
            MOA text or None
        """
        try:
            root = ET.fromstring(xml_content)
            
            # Strategy 1: Find specific MOA subsection (LOINC 43679-0)
            for section in root.iter("{urn:hl7-org:v3}section"):
                code_elem = section.find("{urn:hl7-org:v3}code")
                if code_elem is not None and code_elem.get("code") == "43679-0":
                    # Found MOA subsection
                    text_elem = section.find("{urn:hl7-org:v3}text")
                    if text_elem is not None:
                        moa_text = self._extract_text_recursive(text_elem)
                        moa_text = " ".join(moa_text.split())
                        return moa_text if moa_text else None
            
            # Strategy 2: Check Clinical Pharmacology parent section (34090-1) for subsections
            for section in root.iter("{urn:hl7-org:v3}section"):
                code_elem = section.find("{urn:hl7-org:v3}code")
                if code_elem is not None and code_elem.get("code") == "34090-1":
                    # Check for MOA subsection within this parent
                    for component in section.findall("{urn:hl7-org:v3}component"):
                        subsection = component.find("{urn:hl7-org:v3}section")
                        if subsection is not None:
                            subcode = subsection.find("{urn:hl7-org:v3}code")
                            if subcode is not None and subcode.get("code") == "43679-0":
                                text_elem = subsection.find("{urn:hl7-org:v3}text")
                                if text_elem is not None:
                                    moa_text = self._extract_text_recursive(text_elem)
                                    moa_text = " ".join(moa_text.split())
                                    return moa_text if moa_text else None
            
            return None
            
        except ET.ParseError as e:
            print(f"XML parse error: {e}")
            return None
        except Exception as e:
            print(f"MOA extraction error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _extract_text_recursive(self, element: ET.Element) -> str:
        """
        Recursively extract all text content from an XML element.
        
        Args:
            element: XML element
            
        Returns:
            Concatenated text content
        """
        text_parts = []
        
        # Get element's own text
        if element.text:
            text_parts.append(element.text)
        
        # Recursively get text from children
        for child in element:
            text_parts.append(self._extract_text_recursive(child))
            # Get tail text (text after closing tag)
            if child.tail:
                text_parts.append(child.tail)
        
        return " ".join(text_parts)


# Singleton pattern
_client: Optional[DailyMedClient] = None

def get_dailymed_client() -> DailyMedClient:
    """Get singleton DailyMed client instance."""
    global _client
    if _client is None:
        _client = DailyMedClient()
    return _client
