"""
OpenFDA Mechanism of Action Extractor
======================================
Pulls the specific "Mechanism of Action" section from FDA drug labels
using the openFDA API.

API Documentation: https://open.fda.gov/apis/drug/label/
"""

import requests
from typing import Optional, Dict, List
from dataclasses import dataclass
import re
from functools import lru_cache


@dataclass
class MechanismOfAction:
    """Structured MOA data from FDA label."""
    drug_name: str
    brand_name: Optional[str]
    generic_name: Optional[str]
    moa_text: str
    source: str = "openFDA"
    label_id: Optional[str] = None
    
    def get_summary(self, max_length: int = 200) -> str:
        """Get a short summary of the MOA."""
        if len(self.moa_text) <= max_length:
            return self.moa_text
        return self.moa_text[:max_length].rsplit(' ', 1)[0] + "..."
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return {
            'drug_name': self.drug_name,
            'brand_name': self.brand_name,
            'generic_name': self.generic_name,
            'moa_text': self.moa_text,
            'source': self.source,
            'label_id': self.label_id
        }


class OpenFDAMOAExtractor:
    """
    Client for extracting Mechanism of Action from openFDA drug labels.
    
    This connects to the openFDA API to retrieve structured drug label
    information, specifically focusing on the MOA section.
    """
    
    BASE_URL = "https://api.fda.gov/drug/label.json"
    
    def __init__(self, api_key: Optional[str] = None, timeout: int = 10):
        """
        Initialize the openFDA extractor.
        
        Args:
            api_key: Optional API key for higher rate limits
                    (Without key: 40 requests/minute, 1000 requests/day)
                    (With key: 240 requests/minute, 120000 requests/day)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({'Accept': 'application/json'})
    
    @lru_cache(maxsize=500)
    def get_moa(self, drug_name: str) -> Optional[MechanismOfAction]:
        """
        Retrieve the Mechanism of Action for a drug.
        
        Args:
            drug_name: Brand name or generic name of the drug
        
        Returns:
            MechanismOfAction object or None if not found
        """
        # Search for the drug label
        params = {
            'search': f'openfda.brand_name:"{drug_name}" OR openfda.generic_name:"{drug_name}"',
            'limit': 1
        }
        
        if self.api_key:
            params['api_key'] = self.api_key
        
        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            if not data.get('results'):
                return None
            
            # Extract MOA from the first result
            label = data['results'][0]
            return self._parse_moa_from_label(label, drug_name)
        
        except requests.exceptions.RequestException as e:
            print(f"Error fetching data from openFDA: {e}")
            return None
    
    def get_moa_by_ndc(self, ndc_code: str) -> Optional[MechanismOfAction]:
        """
        Retrieve MOA using National Drug Code (NDC).
        
        Args:
            ndc_code: NDC code (e.g., "0003-2187-13")
        
        Returns:
            MechanismOfAction object or None if not found
        """
        # Clean NDC code (remove dashes)
        clean_ndc = ndc_code.replace('-', '')
        
        params = {
            'search': f'openfda.product_ndc:"{clean_ndc}"',
            'limit': 1
        }
        
        if self.api_key:
            params['api_key'] = self.api_key
        
        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            if not data.get('results'):
                return None
            
            label = data['results'][0]
            drug_name = self._extract_drug_name(label)
            return self._parse_moa_from_label(label, drug_name)
        
        except requests.exceptions.RequestException as e:
            print(f"Error fetching data from openFDA: {e}")
            return None
    
    def search_multiple_drugs(self, drug_names: List[str]) -> Dict[str, Optional[MechanismOfAction]]:
        """
        Retrieve MOA for multiple drugs.
        
        Args:
            drug_names: List of drug names to search
        
        Returns:
            Dictionary mapping drug names to MechanismOfAction objects
        """
        results = {}
        
        for drug_name in drug_names:
            results[drug_name] = self.get_moa(drug_name)
        
        return results
    
    def _parse_moa_from_label(self, label: Dict, drug_name: str) -> Optional[MechanismOfAction]:
        """
        Parse MOA section from FDA label data.
        
        Args:
            label: Raw label data from openFDA
            drug_name: Name of the drug being queried
        
        Returns:
            MechanismOfAction object or None if MOA section not found
        """
        # Try to get MOA text from various possible fields
        moa_text = None
        
        # Primary MOA field
        if 'mechanism_of_action' in label:
            moa_text = ' '.join(label['mechanism_of_action'])
        
        # Fallback: Clinical pharmacology section (often contains MOA)
        elif 'clinical_pharmacology' in label:
            clinical_pharm = ' '.join(label['clinical_pharmacology'])
            # Try to extract MOA section from clinical pharmacology
            moa_text = self._extract_moa_from_clinical_pharm(clinical_pharm)
        
        if not moa_text:
            return None
        
        # Clean up the text
        moa_text = self._clean_moa_text(moa_text)
        
        # Extract brand and generic names from openFDA section
        openfda = label.get('openfda', {})
        brand_name = openfda.get('brand_name', [None])[0] if 'brand_name' in openfda else None
        generic_name = openfda.get('generic_name', [None])[0] if 'generic_name' in openfda else None
        
        # Get label ID
        label_id = label.get('id', None)
        
        return MechanismOfAction(
            drug_name=drug_name,
            brand_name=brand_name,
            generic_name=generic_name,
            moa_text=moa_text,
            label_id=label_id
        )
    
    def _extract_moa_from_clinical_pharm(self, clinical_pharm_text: str) -> Optional[str]:
        """
        Extract MOA subsection from clinical pharmacology text.
        
        Args:
            clinical_pharm_text: Full clinical pharmacology section
        
        Returns:
            MOA text or None if not found
        """
        # Look for MOA section headers
        patterns = [
            r'Mechanism of Action[:\s]+(.*?)(?=\n\s*\n|\Z)',
            r'MOA[:\s]+(.*?)(?=\n\s*\n|\Z)',
            r'(?:^|\n)Mechanism[:\s]+(.*?)(?=\n\s*[A-Z]|\Z)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, clinical_pharm_text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1).strip()
        
        # If no specific section found, return first paragraph (often contains MOA)
        paragraphs = clinical_pharm_text.split('\n\n')
        if paragraphs:
            return paragraphs[0].strip()
        
        return None
    
    def _clean_moa_text(self, text: str) -> str:
        """
        Clean and format MOA text.
        
        Args:
            text: Raw MOA text
        
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common label artifacts
        text = re.sub(r'\[.+?\]', '', text)  # Remove references like [1], [2]
        text = re.sub(r'\(see.*?\)', '', text, flags=re.IGNORECASE)  # Remove cross-references
        
        # Trim
        text = text.strip()
        
        return text
    
    def _extract_drug_name(self, label: Dict) -> str:
        """
        Extract primary drug name from label.
        
        Args:
            label: Raw label data
        
        Returns:
            Drug name (prefers brand name over generic)
        """
        openfda = label.get('openfda', {})
        
        if 'brand_name' in openfda and openfda['brand_name']:
            return openfda['brand_name'][0]
        elif 'generic_name' in openfda and openfda['generic_name']:
            return openfda['generic_name'][0]
        else:
            return "Unknown"
    
    def get_full_label(self, drug_name: str) -> Optional[Dict]:
        """
        Retrieve the complete FDA label for a drug.
        
        Useful if you need additional sections beyond MOA
        (e.g., indications, dosing, warnings).
        
        Args:
            drug_name: Brand or generic name
        
        Returns:
            Complete label dictionary or None
        """
        params = {
            'search': f'openfda.brand_name:"{drug_name}" OR openfda.generic_name:"{drug_name}"',
            'limit': 1
        }
        
        if self.api_key:
            params['api_key'] = self.api_key
        
        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get('results'):
                return data['results'][0]
            
            return None
        
        except requests.exceptions.RequestException as e:
            print(f"Error fetching label: {e}")
            return None
    
    def get_available_sections(self, drug_name: str) -> List[str]:
        """
        Get a list of all available sections in a drug's label.
        
        Args:
            drug_name: Brand or generic name
        
        Returns:
            List of section names
        """
        label = self.get_full_label(drug_name)
        
        if not label:
            return []
        
        # Filter for common label sections
        section_fields = [
            'indications_and_usage', 'dosage_and_administration',
            'contraindications', 'warnings_and_cautions', 'adverse_reactions',
            'drug_interactions', 'use_in_specific_populations',
            'clinical_pharmacology', 'mechanism_of_action',
            'pharmacokinetics', 'description', 'clinical_studies'
        ]
        
        available = [field for field in section_fields if field in label]
        
        return available


# Convenience function for quick MOA lookup
def get_drug_moa(drug_name: str, api_key: Optional[str] = None) -> Optional[MechanismOfAction]:
    """
    Quick MOA lookup without creating an extractor instance.
    
    Args:
        drug_name: Brand or generic name
        api_key: Optional API key
    
    Returns:
        MechanismOfAction object or None
    """
    extractor = OpenFDAMOAExtractor(api_key=api_key)
    return extractor.get_moa(drug_name)


if __name__ == "__main__":
    # Example usage
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python openfda_moa_extractor.py <drug_name>")
        print("\nExamples:")
        print("  python openfda_moa_extractor.py Humira")
        print("  python openfda_moa_extractor.py Keytruda")
        print("  python openfda_moa_extractor.py Lipitor")
        sys.exit(1)
    
    drug_name = ' '.join(sys.argv[1:])
    
    print(f"Searching openFDA for: {drug_name}")
    print("=" * 60)
    
    moa = get_drug_moa(drug_name)
    
    if moa:
        print(f"\n✓ Found MOA for: {moa.brand_name or moa.generic_name}")
        print(f"\nBrand Name: {moa.brand_name or 'N/A'}")
        print(f"Generic Name: {moa.generic_name or 'N/A'}")
        print(f"\nMechanism of Action:")
        print("-" * 60)
        print(moa.moa_text)
        print("-" * 60)
        print(f"\nLabel ID: {moa.label_id}")
    else:
        print(f"\n✗ No MOA found for: {drug_name}")
        print("\nTroubleshooting:")
        print("  - Check spelling (try brand name AND generic name)")
        print("  - Some drugs may not have MOA sections in their labels")
        print("  - Very new drugs may not be in openFDA yet")
