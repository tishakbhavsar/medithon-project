"""
Phase 1 — RxNorm API Client
============================

Client for RxNorm API to resolve drug names to RxCUI identifiers.
This is the PRIMARY MOLECULE AUTHORITY for Phase 1.

API Documentation: https://rxnav.nlm.nih.gov/RxNormAPIs.html
"""

import requests
from typing import Optional, Dict, List, Any
from dataclasses import dataclass


@dataclass
class RxNormResult:
    """Result from RxNorm API lookup."""
    rxcui: str
    name: str
    synonym: Optional[str] = None
    tty: Optional[str] = None  # Term type (IN=ingredient, BN=brand name, etc.)
    
    def is_ingredient(self) -> bool:
        """Check if this is an ingredient-level result."""
        return self.tty == "IN" if self.tty else False


class RxNormClient:
    """
    Client for RxNorm REST API.
    
    Primary use cases for Phase 1:
    1. Resolve brand/generic name → RxCUI
    2. Get ingredient from brand name
    3. Normalize drug names
    """
    
    BASE_URL = "https://rxnav.nlm.nih.gov/REST"
    
    def __init__(self, timeout: int = 10):
        """
        Initialize RxNorm client.
        
        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self.session = requests.Session()
    
    def get_rxcui(self, name: str, search_type: str = "approximate") -> Optional[RxNormResult]:
        """
        Get RxCUI for a drug name.
        
        Args:
            name: Drug name to search
            search_type: "exact" or "approximate" (default)
            
        Returns:
            RxNormResult if found, None otherwise
        """
        endpoint = f"{self.BASE_URL}/rxcui.json"
        params = {
            "name": name,
            "search": 1 if search_type == "approximate" else 0
        }
        
        try:
            response = self.session.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            # Extract RxCUI from response
            id_group = data.get("idGroup", {})
            rxcui_list = id_group.get("rxnormId", [])
            
            if rxcui_list and len(rxcui_list) > 0:
                rxcui = rxcui_list[0]  # Take first match
                return RxNormResult(
                    rxcui=rxcui,
                    name=name
                )
            
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"RxNorm API error for '{name}': {e}")
            return None
    
    def get_ingredient_from_brand(self, brand_name: str) -> Optional[RxNormResult]:
        """
        Get ingredient (INN) from a brand name.
        
        Args:
            brand_name: Brand name to resolve
            
        Returns:
            RxNormResult with ingredient info if found
        """
        # First, get RxCUI for brand
        brand_result = self.get_rxcui(brand_name)
        if not brand_result:
            return None
        
        # Then get related ingredients
        endpoint = f"{self.BASE_URL}/rxcui/{brand_result.rxcui}/related.json"
        params = {"tty": "IN"}  # Only ingredients
        
        try:
            response = self.session.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            # Extract ingredient
            related_group = data.get("relatedGroup", {})
            concept_group = related_group.get("conceptGroup", [])
            
            for group in concept_group:
                if group.get("tty") == "IN":
                    concepts = group.get("conceptProperties", [])
                    if concepts and len(concepts) > 0:
                        concept = concepts[0]
                        return RxNormResult(
                            rxcui=concept.get("rxcui"),
                            name=concept.get("name"),
                            tty="IN"
                        )
            
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"RxNorm ingredient lookup error for '{brand_name}': {e}")
            return None
    
    def get_all_properties(self, rxcui: str) -> Optional[Dict[str, Any]]:
        """
        Get all properties for an RxCUI.
        
        Args:
            rxcui: RxCUI to look up
            
        Returns:
            Dict with all properties
        """
        endpoint = f"{self.BASE_URL}/rxcui/{rxcui}/allProperties.json"
        params = {"prop": "all"}
        
        try:
            response = self.session.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            return data.get("propConceptGroup", {}).get("propConcept", [])
            
        except requests.exceptions.RequestException as e:
            print(f"RxNorm properties error for RxCUI '{rxcui}': {e}")
            return None
    
    def normalize_name(self, name: str) -> Optional[str]:
        """
        Normalize a drug name using RxNorm.
        
        Args:
            name: Drug name to normalize
            
        Returns:
            Normalized name if found
        """
        result = self.get_rxcui(name)
        if result:
            # Get properties to get proper name
            props = self.get_all_properties(result.rxcui)
            if props:
                for prop in props:
                    if prop.get("propName") == "RxNorm Name":
                        return prop.get("propValue")
        
        return None
    
    def verify_ingredient(self, name: str) -> bool:
        """
        Verify that a name is a valid RxNorm ingredient.
        
        Args:
            name: Name to verify
            
        Returns:
            True if valid ingredient
        """
        result = self.get_rxcui(name)
        if not result:
            return False
        
        # Check if it's an ingredient-level concept
        endpoint = f"{self.BASE_URL}/rxcui/{result.rxcui}/property.json"
        params = {"propName": "TTY"}
        
        try:
            response = self.session.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            prop_concept_group = data.get("propConceptGroup", {})
            prop_concepts = prop_concept_group.get("propConcept", [])
            
            for prop in prop_concepts:
                if prop.get("propValue") == "IN":
                    return True
            
            return False
            
        except requests.exceptions.RequestException as e:
            print(f"RxNorm verification error for '{name}': {e}")
            return False
    
    def get_product_rxcuis(self, ingredient_rxcui: str) -> List[str]:
        """
        PHASE 2: Expand ingredient-level RxCUI to product-level RxCUIs.
        
        This is REQUIRED for openFDA queries which need product-level RxCUIs.
        
        Returns both:
        - SCD (Semantic Clinical Drug) = generic products
        - SBD (Semantic Branded Drug) = brand products
        
        Args:
            ingredient_rxcui: Ingredient-level RxCUI (e.g., "6918" for metoprolol)
            
        Returns:
            List of product-level RxCUIs
        """
        endpoint = f"{self.BASE_URL}/rxcui/{ingredient_rxcui}/related.json"
        
        try:
            product_rxcuis = []
            
            # Query SCD (Semantic Clinical Drug - generic products)
            response = self.session.get(
                endpoint,
                params={"tty": "SCD"},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            # Parse SCD results
            related_group = data.get("relatedGroup", {})
            concept_groups = related_group.get("conceptGroup", [])
            
            for group in concept_groups:
                tty = group.get("tty")
                if tty == "SCD":
                    concepts = group.get("conceptProperties", [])
                    for concept in concepts:
                        rxcui = concept.get("rxcui")
                        if rxcui:
                            product_rxcuis.append(rxcui)
            
            # Query SBD (Semantic Branded Drug - brand products)
            response = self.session.get(
                endpoint,
                params={"tty": "SBD"},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            
            # Parse SBD results
            related_group = data.get("relatedGroup", {})
            concept_groups = related_group.get("conceptGroup", [])
            
            for group in concept_groups:
                tty = group.get("tty")
                if tty == "SBD":
                    concepts = group.get("conceptProperties", [])
                    for concept in concepts:
                        rxcui = concept.get("rxcui")
                        if rxcui:
                            product_rxcuis.append(rxcui)
            
            return product_rxcuis
            
        except requests.exceptions.RequestException as e:
            print(f"RxNorm product expansion error: {e}")
            return []
    
    def search_approximate(self, name: str, max_results: int = 10) -> List[RxNormResult]:
        """
        Approximate search for drug names.
        
        Args:
            name: Search term
            max_results: Maximum number of results
            
        Returns:
            List of RxNormResult objects
        """
        endpoint = f"{self.BASE_URL}/approximateTerm.json"
        params = {
            "term": name,
            "maxEntries": max_results
        }
        
        try:
            response = self.session.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            results = []
            approximate_group = data.get("approximateGroup", {})
            candidates = approximate_group.get("candidate", [])
            
            for candidate in candidates:
                results.append(RxNormResult(
                    rxcui=candidate.get("rxcui"),
                    name=candidate.get("name"),
                    tty=candidate.get("rank")  # Using rank as proxy
                ))
            
            return results
            
        except requests.exceptions.RequestException as e:
            print(f"RxNorm approximate search error for '{name}': {e}")
            return []


# Global client instance
_rxnorm_client = None

def get_rxnorm_client() -> RxNormClient:
    """Get singleton RxNorm client instance."""
    global _rxnorm_client
    if _rxnorm_client is None:
        _rxnorm_client = RxNormClient()
    return _rxnorm_client
