"""
Billing Code Client (Phase 6 - Administrative/Financial Ingestion)
===================================================================

Client for querying and ingesting billing codes:
- HCPCS (Healthcare Common Procedure Coding System)
- ICD-10 billing codes
- ATC (Anatomical Therapeutic Chemical) codes
- Indian billing codes (if standardized)

Data Sources:
- CMS HCPCS codes (CSV files)
- WHO ATC codes (web scraping/API)
- RxNorm to ATC mapping (NLM)
- Custom mappings for Indian codes

Current Status: Ingestion framework ready + placeholder data
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Optional, List, Dict, Any
import requests
import csv
import io
from datetime import datetime
from ontology.entities import BillingCode


class BillingCodeClient:
    """
    Client for querying and ingesting billing codes.
    
    Supports:
    - HCPCS code lookup
    - ATC code lookup via RxNorm
    - Batch ingestion from CSV files
    - Real-time API queries (when available)
    """
    
    def __init__(self, use_cache: bool = True):
        """
        Initialize billing code client.
        
        Args:
            use_cache: Whether to use cached data (placeholder mode)
        """
        self.use_cache = use_cache
        self.placeholder_codes = self._get_placeholder_codes()
        self.rxnorm_api_base = "https://rxnav.nlm.nih.gov/REST"
        
        # Cache for ingested codes
        self.ingested_codes: Dict[str, BillingCode] = {}
    
    def get_billing_code_for_drug(self, rxcui: str) -> Optional[BillingCode]:
        """
        Get primary billing code for a drug.
        
        Args:
            rxcui: RxNorm RxCUI
        
        Returns:
            BillingCode if found, None otherwise
        """
        # Check cache first
        if rxcui in self.ingested_codes:
            return self.ingested_codes[rxcui]
        
        # Use placeholder data for now
        if self.use_cache and rxcui in self.placeholder_codes:
            return self.placeholder_codes[rxcui]
        
        # Try to fetch from RxNorm -> ATC mapping
        atc_code = self._get_atc_from_rxnorm(rxcui)
        if atc_code:
            billing_code = BillingCode(
                code=atc_code,
                code_system="ATC",
                description=f"ATC code for RxCUI {rxcui}",
                billable_unit="per unit",
                reimbursement_amount_inr=0.0,  # Would need pricing database
                effective_date=datetime.now().strftime("%Y-%m-%d")
            )
            self.ingested_codes[rxcui] = billing_code
            return billing_code
        
        return None
    
    def get_all_codes_for_drug(self, rxcui: str) -> List[BillingCode]:
        """
        Get all billing codes associated with a drug.
        
        A drug may have multiple codes:
        - HCPCS code for injection
        - ATC code for classification
        - ICD-10 for diagnosis-related billing
        
        Args:
            rxcui: RxNorm RxCUI
        
        Returns:
            List of BillingCode objects
        """
        codes = []
        
        # Get primary code
        primary = self.get_billing_code_for_drug(rxcui)
        if primary:
            codes.append(primary)
        
        # Get ATC code
        atc_code = self._get_atc_from_rxnorm(rxcui)
        if atc_code and (not primary or primary.code != atc_code):
            codes.append(BillingCode(
                code=atc_code,
                code_system="ATC",
                description=f"ATC classification for RxCUI {rxcui}",
                billable_unit="classification",
                reimbursement_amount_inr=0.0,
                effective_date=datetime.now().strftime("%Y-%m-%d")
            ))
        
        return codes
    
    def search_by_code(self, code: str, code_system: str = "HCPCS") -> Optional[BillingCode]:
        """
        Search for billing code by code number.
        
        Args:
            code: Billing code (e.g., "J0171")
            code_system: Code system (HCPCS, ICD-10, ATC)
        
        Returns:
            BillingCode if found
        """
        # Search in ingested codes first
        for billing_code in self.ingested_codes.values():
            if billing_code.code == code and billing_code.code_system == code_system:
                return billing_code
        
        # Search in placeholder codes
        if self.use_cache:
            for billing_code in self.placeholder_codes.values():
                if billing_code.code == code and billing_code.code_system == code_system:
                    return billing_code
        
        return None
    
    def _get_atc_from_rxnorm(self, rxcui: str) -> Optional[str]:
        """
        Get ATC code for a drug using RxNorm API.
        
        RxNorm provides mapping to ATC codes via their REST API.
        
        Args:
            rxcui: RxNorm RxCUI
        
        Returns:
            ATC code string if found, None otherwise
        """
        try:
            url = f"{self.rxnorm_api_base}/rxcui/{rxcui}/property.json?propName=ATC"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "propConceptGroup" in data:
                    prop_concept_group = data["propConceptGroup"]
                    if "propConcept" in prop_concept_group:
                        prop_concepts = prop_concept_group["propConcept"]
                        if prop_concepts and len(prop_concepts) > 0:
                            return prop_concepts[0].get("propValue")
        except Exception as e:
            # Silently fail - this is optional enrichment
            pass
        
        return None
    
    def ingest_from_csv(self, csv_path: str, rxcui_column: str = "rxcui",
                        code_column: str = "code", code_system: str = "HCPCS") -> int:
        """
        Ingest billing codes from a CSV file.
        
        Expected CSV format:
        rxcui,code,description,billable_unit,reimbursement_inr,effective_date
        
        Args:
            csv_path: Path to CSV file
            rxcui_column: Column name for RxCUI
            code_column: Column name for billing code
            code_system: Code system (HCPCS, ATC, etc.)
        
        Returns:
            Number of codes ingested
        """
        count = 0
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rxcui = row.get(rxcui_column)
                    code = row.get(code_column)
                    
                    if not rxcui or not code:
                        continue
                    
                    billing_code = BillingCode(
                        code=code,
                        code_system=code_system,
                        description=row.get('description', f'{code_system} code {code}'),
                        billable_unit=row.get('billable_unit', 'per unit'),
                        reimbursement_amount_inr=float(row.get('reimbursement_inr', 0.0)),
                        effective_date=row.get('effective_date', datetime.now().strftime("%Y-%m-%d"))
                    )
                    
                    self.ingested_codes[rxcui] = billing_code
                    count += 1
        
        except Exception as e:
            print(f"Error ingesting from CSV: {e}")
        
        return count
    
    def ingest_from_dict(self, mappings: Dict[str, Dict[str, Any]]) -> int:
        """
        Ingest billing codes from a dictionary.
        
        Args:
            mappings: Dict mapping RxCUI to billing code info
                     {rxcui: {code, code_system, description, ...}}
        
        Returns:
            Number of codes ingested
        """
        count = 0
        
        for rxcui, code_data in mappings.items():
            try:
                billing_code = BillingCode(
                    code=code_data['code'],
                    code_system=code_data.get('code_system', 'HCPCS'),
                    description=code_data.get('description', ''),
                    billable_unit=code_data.get('billable_unit', 'per unit'),
                    reimbursement_amount_inr=code_data.get('reimbursement_inr', 0.0),
                    effective_date=code_data.get('effective_date', datetime.now().strftime("%Y-%m-%d"))
                )
                
                self.ingested_codes[rxcui] = billing_code
                count += 1
            
            except Exception as e:
                print(f"Error ingesting code for RxCUI {rxcui}: {e}")
        
        return count
    
    def _get_placeholder_codes(self) -> dict:
        """
        Get placeholder billing codes.
        
        These are EXAMPLES only - not real data.
        Replace with actual database queries in production.
        """
        return {
            "198440": BillingCode(
                code="J0171",
                code_system="HCPCS",
                description="Injection, Adrenalin, epinephrine, 0.1 mg",
                billable_unit="per 0.1 mg",
                reimbursement_amount_inr=150.00,
                effective_date="2025-01-01"
            ),
            "197361": BillingCode(
                code="J1644",
                code_system="HCPCS",
                description="Injection, heparin sodium, per 1000 units",
                billable_unit="per 1000 units",
                reimbursement_amount_inr=200.00,
                effective_date="2025-01-01"
            ),
            "153165": BillingCode(
                code="J1946",
                code_system="HCPCS",
                description="Injection, lisinopril, 10 mg",
                billable_unit="per 10 mg",
                reimbursement_amount_inr=50.00,
                effective_date="2025-01-01"
            ),
        }


# Future integration notes
INTEGRATION_NOTES = """
=============================================================================
Billing Code Integration - Future Implementation Guide
=============================================================================

Data Sources to Integrate:
---------------------------

1. HCPCS (Healthcare Common Procedure Coding System)
   - Source: CMS (Centers for Medicare & Medicaid Services)
   - URL: https://www.cms.gov/medicare/coding-billing/healthcare-common-procedure-system
   - Format: CSV/Excel downloadable files
   - Update frequency: Quarterly

2. ICD-10 Codes
   - Source: WHO ICD-10
   - URL: https://icd.who.int/browse10/2019/en
   - Note: Used for diagnosis billing, not drug billing

3. ATC Codes (Anatomical Therapeutic Chemical)
   - Source: WHO Collaborating Centre for Drug Statistics Methodology
   - URL: https://www.whocc.no/atc_ddd_index/
   - Format: Web scraping or API (if available)

4. Indian Billing Codes
   - Source: Insurance Regulatory and Development Authority of India (IRDAI)
   - Check for standardized drug billing codes
   - May vary by insurance provider

Implementation Steps:
---------------------

1. Download HCPCS code files from CMS
2. Parse CSV and map drug names to RxCUI
3. Create BillingCode entities
4. Store in graph database
5. Link to Drug entities using has_billing_code predicate

Example Query After Integration:
---------------------------------

```cypher
MATCH (drug:Drug {rxcui: "198440"})-[:has_billing_code]->(code:BillingCode)
RETURN drug.inn_name, code.code, code.reimbursement_amount_inr
```

Graph Pattern:
--------------

Drug (rxcui=198440)
  |
  |--- has_billing_code ---> BillingCode (HCPCS_J0171)
  |
  |--- covered_by ----------> InsurancePlan (CGHS)
  |
  |--- requires_prior_auth -> PriorAuthorization (pa_198440_CGHS)

"""


if __name__ == "__main__":
    print("=" * 80)
    print("Billing Code Client - Phase 6 Future-Proofing Hook")
    print("=" * 80)
    
    print("\nCurrent Status: PLACEHOLDER ONLY")
    print("This client demonstrates the ontology structure.")
    print("Real data ingestion not yet implemented.\n")
    
    client = BillingCodeClient()
    
    print("Example 1: Get billing code for drug")
    print("-" * 80)
    code = client.get_billing_code_for_drug("198440")
    if code:
        print(f"Drug RxCUI: 198440")
        print(f"  Billing Code: {code.code_system} {code.code}")
        print(f"  Description: {code.description}")
        print(f"  Billable Unit: {code.billable_unit}")
        print(f"  Reimbursement: ₹{code.reimbursement_amount_inr}")
    
    print("\n" + "=" * 80)
    print("Integration Notes:")
    print("=" * 80)
    print(INTEGRATION_NOTES)
