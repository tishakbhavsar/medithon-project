"""
Prior Authorization Client (Phase 6 - Administrative/Financial Ingestion)
==========================================================================

Client for querying and ingesting prior authorization requirements.

Prior authorization is required by insurance plans for certain
high-cost or restricted medications before they will be covered.

Data Sources:
- Insurance plan PA policies
- Government scheme PA requirements (CGHS, PM-JAY, ECHS)
- Private insurance formulary restrictions
- CSV files with PA criteria

Current Status: Ingestion framework ready + placeholder data
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Optional, List, Dict, Any
import csv
from datetime import datetime
from ontology.entities import PriorAuthorization


class PriorAuthorizationClient:
    """
    Client for querying and ingesting prior authorization requirements.
    
    Supports:
    - PA requirement checking
    - PA details retrieval
    - Batch ingestion from CSV files
    - PA criteria management
    """
    
    def __init__(self, use_cache: bool = True):
        """
        Initialize prior authorization client.
        
        Args:
            use_cache: Whether to use cached placeholder data
        """
        self.use_cache = use_cache
        self.placeholder_auths = self._get_placeholder_auths()
        
        # Cache for ingested PA requirements
        self.ingested_auths: Dict[str, PriorAuthorization] = {}
    
    def check_prior_auth_required(self, drug_rxcui: str, insurance_plan_id: str) -> bool:
        """
        Check if prior authorization is required.
        
        Args:
            drug_rxcui: Drug RxCUI
            insurance_plan_id: Insurance plan ID
        
        Returns:
            True if prior auth required, False otherwise
        """
        auth_id = PriorAuthorization.generate_id(drug_rxcui, insurance_plan_id)
        
        # Check ingested auths first
        if auth_id in self.ingested_auths:
            return self.ingested_auths[auth_id].required
        
        # Fall back to placeholder data
        if self.use_cache and auth_id in self.placeholder_auths:
            auth = self.placeholder_auths[auth_id]
            return auth.required if auth else False
        
        # Default: no PA required if not specified
        return False
    
    def get_prior_auth_details(self, drug_rxcui: str, insurance_plan_id: str) -> Optional[PriorAuthorization]:
        """
        Get prior authorization details.
        
        Args:
            drug_rxcui: Drug RxCUI
            insurance_plan_id: Insurance plan ID
        
        Returns:
            PriorAuthorization if exists
        """
        auth_id = PriorAuthorization.generate_id(drug_rxcui, insurance_plan_id)
        
        # Check ingested auths first
        if auth_id in self.ingested_auths:
            return self.ingested_auths[auth_id]
        
        # Fall back to placeholder data
        if self.use_cache and auth_id in self.placeholder_auths:
            return self.placeholder_auths.get(auth_id)
        
        return None
    
    def get_all_prior_auths_for_plan(self, insurance_plan_id: str) -> List[PriorAuthorization]:
        """
        Get all prior authorizations for an insurance plan.
        
        Args:
            insurance_plan_id: Insurance plan ID
        
        Returns:
            List of prior authorizations
        """
        auths = []
        
        # Get from ingested data
        for auth in self.ingested_auths.values():
            if auth.insurance_plan_id == insurance_plan_id:
                auths.append(auth)
        
        # Add from placeholder data if using cache
        if self.use_cache:
            for auth in self.placeholder_auths.values():
                if auth.insurance_plan_id == insurance_plan_id and auth not in auths:
                    auths.append(auth)
        
        return auths
    
    def get_all_prior_auths_for_drug(self, drug_rxcui: str) -> List[PriorAuthorization]:
        """
        Get all prior authorizations for a drug across all plans.
        
        Args:
            drug_rxcui: Drug RxCUI
        
        Returns:
            List of prior authorizations
        """
        auths = []
        
        # Get from ingested data
        for auth in self.ingested_auths.values():
            if auth.drug_rxcui == drug_rxcui:
                auths.append(auth)
        
        # Add from placeholder data if using cache
        if self.use_cache:
            for auth in self.placeholder_auths.values():
                if auth.drug_rxcui == drug_rxcui and auth not in auths:
                    auths.append(auth)
        
        return auths
    
    def ingest_prior_auth(self, pa_data: Dict[str, Any]) -> PriorAuthorization:
        """
        Ingest a single prior authorization requirement.
        
        Args:
            pa_data: Dictionary with PA information
                    {drug_rxcui, insurance_plan_id, required, criteria, 
                     documentation_required, turnaround_days, metadata}
        
        Returns:
            PriorAuthorization object
        """
        auth_id = PriorAuthorization.generate_id(
            pa_data['drug_rxcui'],
            pa_data['insurance_plan_id']
        )
        
        pa = PriorAuthorization(
            auth_id=auth_id,
            drug_rxcui=pa_data['drug_rxcui'],
            insurance_plan_id=pa_data['insurance_plan_id'],
            required=pa_data.get('required', False),
            criteria=pa_data.get('criteria', []),
            documentation_required=pa_data.get('documentation_required', []),
            turnaround_days=pa_data.get('turnaround_days', 7),
            metadata=pa_data.get('metadata', {})
        )
        
        # Store in cache
        self.ingested_auths[auth_id] = pa
        
        return pa
    
    def ingest_from_csv(self, csv_path: str) -> int:
        """
        Ingest prior authorization requirements from a CSV file.
        
        Expected CSV format:
        drug_rxcui,insurance_plan_id,required,criteria,documentation_required,turnaround_days
        
        Where criteria and documentation_required are semicolon-separated lists.
        
        Args:
            csv_path: Path to CSV file
        
        Returns:
            Number of PA requirements ingested
        """
        count = 0
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        # Parse criteria list
                        criteria_str = row.get('criteria', '')
                        criteria = [
                            c.strip() 
                            for c in criteria_str.split(';') 
                            if c.strip()
                        ]
                        
                        # Parse documentation list
                        doc_str = row.get('documentation_required', '')
                        documentation = [
                            d.strip() 
                            for d in doc_str.split(';') 
                            if d.strip()
                        ]
                        
                        # Parse required field
                        required_str = row.get('required', 'false').lower()
                        required = required_str in ['true', '1', 'yes']
                        
                        pa_data = {
                            'drug_rxcui': row['drug_rxcui'],
                            'insurance_plan_id': row['insurance_plan_id'],
                            'required': required,
                            'criteria': criteria,
                            'documentation_required': documentation,
                            'turnaround_days': int(row.get('turnaround_days', 7)),
                            'metadata': {}
                        }
                        
                        self.ingest_prior_auth(pa_data)
                        count += 1
                    
                    except Exception as e:
                        print(f"Error ingesting PA requirement: {e}")
        
        except Exception as e:
            print(f"Error reading CSV file: {e}")
        
        return count
    
    def bulk_ingest(self, pa_list: List[Dict[str, Any]]) -> int:
        """
        Bulk ingest multiple prior authorization requirements.
        
        Args:
            pa_list: List of PA data dictionaries
        
        Returns:
            Number of PA requirements ingested
        """
        count = 0
        
        for pa_data in pa_list:
            try:
                self.ingest_prior_auth(pa_data)
                count += 1
            except Exception as e:
                print(f"Error ingesting PA: {e}")
        
        return count
    
    def _get_placeholder_auths(self) -> dict:
        """
        Get placeholder prior authorizations.
        
        These are EXAMPLES only - not real data.
        Replace with actual database queries in production.
        """
        # Example: High-cost biologics require prior auth
        pa1 = PriorAuthorization(
            auth_id=PriorAuthorization.generate_id("198440", "CGHS"),
            drug_rxcui="198440",
            insurance_plan_id="CGHS",
            required=True,
            criteria=[
                "Failed first-line therapy",
                "Documented disease severity",
                "No contraindications"
            ],
            documentation_required=[
                "Medical records (last 6 months)",
                "Previous treatment history",
                "Current lab reports"
            ],
            turnaround_days=7,
            metadata={
                "category": "High-cost medication",
                "appeal_process": "Available if denied"
            }
        )
        
        # Example: Generic drug - no prior auth needed
        pa2 = PriorAuthorization(
            auth_id=PriorAuthorization.generate_id("153165", "CGHS"),
            drug_rxcui="153165",  # Lisinopril - common generic
            insurance_plan_id="CGHS",
            required=False,
            metadata={
                "category": "Generic medication",
                "note": "No prior authorization required"
            }
        )
        
        # Example: Restricted medication for PM-JAY
        pa3 = PriorAuthorization(
            auth_id=PriorAuthorization.generate_id("198440", "PMJAY"),
            drug_rxcui="198440",
            insurance_plan_id="PMJAY",
            required=True,
            criteria=[
                "Specialist recommendation required",
                "Treatment at empaneled hospital only"
            ],
            documentation_required=[
                "Specialist prescription",
                "Hospital admission papers"
            ],
            turnaround_days=3,
            metadata={
                "category": "Restricted under PM-JAY"
            }
        )
        
        return {
            pa1.auth_id: pa1,
            pa2.auth_id: pa2,
            pa3.auth_id: pa3,
        }


# Future integration notes
INTEGRATION_NOTES = """
=============================================================================
Prior Authorization Integration - Future Implementation Guide
=============================================================================

What is Prior Authorization?
-----------------------------

Prior authorization (PA) is approval from an insurance plan BEFORE
a medication is dispensed. It's required for:

1. High-cost medications (biologics, specialty drugs)
2. Medications with abuse potential (controlled substances)
3. Medications with safety concerns
4. Off-label use of approved drugs
5. Non-formulary drugs

PA Process Flow:
----------------

1. Prescriber prescribes medication
2. Pharmacy checks if PA required
3. If yes, prescriber submits PA request with:
   - Clinical justification
   - Treatment history
   - Lab reports
   - Medical records
4. Insurance plan reviews (3-7 days typically)
5. Approval or denial
6. If denied, appeal process available

Data Sources to Integrate:
---------------------------

1. Insurance Plan Formularies
   - Each plan specifies which drugs require PA
   - Updated quarterly
   - Available on plan websites (usually PDF)

2. Government Scheme Guidelines
   - CGHS: Check CGHS formulary and restrictions
   - PM-JAY: Package-based restrictions
   - ECHS: Polyclinic vs referral hospital restrictions

3. CDSCO Schedule Classifications
   - Schedule H1: Restricted prescription
   - Schedule X: Extra restrictions
   - May correlate with PA requirements

4. Drug Cost Thresholds
   - Plans often require PA for drugs above cost threshold
   - Example: >Rs.10,000 per month

Implementation Steps:
---------------------

1. Download formulary PDFs from insurance websites
2. Parse PA requirement sections
3. Extract criteria and documentation requirements
4. Map drug names to RxCUI
5. Create PriorAuthorization entities
6. Link to Drug and InsurancePlan using predicates

Example Queries After Integration:
-----------------------------------

Query 1: Does this drug require PA for CGHS?
```cypher
MATCH (drug:Drug {rxcui: "198440"})-[:requires_prior_authorization]->(pa:PriorAuthorization)
WHERE pa.insurance_plan_id = "CGHS"
RETURN pa.required, pa.criteria, pa.turnaround_days
```

Query 2: What drugs require PA for PM-JAY?
```cypher
MATCH (drug:Drug)-[:requires_prior_authorization]->(pa:PriorAuthorization)
WHERE pa.insurance_plan_id = "PMJAY" AND pa.required = true
RETURN drug.inn_name, pa.criteria
```

Query 3: Compare PA requirements across plans
```cypher
MATCH (drug:Drug {inn_name: "metformin"})-[:requires_prior_authorization]->(pa:PriorAuthorization)
RETURN pa.insurance_plan_id, pa.required, pa.turnaround_days
```

Graph Pattern:
--------------

Drug (rxcui=198440)
  |
  |--- requires_prior_auth ---> PriorAuthorization (pa_198440_CGHS)
  |                             |
  |                             |--- insurance_plan_id = "CGHS"
  |                             |--- required = true
  |                             |--- criteria = [...]
  |                             |--- turnaround_days = 7
  |
  |<--- covers --------------- InsurancePlan (CGHS)

Clinical Decision Support Integration:
---------------------------------------

When integrated with decision support system:

1. Doctor prescribes drug
2. System checks: drug.rxcui → requires_prior_authorization → pa.required
3. If PA required:
   - Alert doctor
   - Show criteria needed
   - Show documentation required
   - Show turnaround time
   - Suggest alternatives without PA (if available)

Real-World Complexity:
----------------------

1. Criteria Variability: PA criteria differ by plan, indication, patient age
2. Step Therapy: Some plans require trying cheaper alternatives first
3. Quantity Limits: PA may be needed for quantities above limit
4. Indication-Specific: Same drug may need PA for one indication but not another
5. Temporal: PA is time-limited (e.g., valid for 6 months)

"""


if __name__ == "__main__":
    print("=" * 80)
    print("Prior Authorization Client - Phase 6 Future-Proofing Hook")
    print("=" * 80)
    
    print("\nCurrent Status: PLACEHOLDER ONLY")
    print("This client demonstrates the ontology structure.")
    print("Real data ingestion not yet implemented.\n")
    
    client = PriorAuthorizationClient()
    
    print("Example 1: Check if prior auth required")
    print("-" * 80)
    test_cases = [
        ("198440", "CGHS", "High-cost medication"),
        ("153165", "CGHS", "Common generic"),
        ("198440", "PMJAY", "Under PM-JAY")
    ]
    
    for rxcui, plan_id, description in test_cases:
        required = client.check_prior_auth_required(rxcui, plan_id)
        status = "⚠️ REQUIRED" if required else "✅ NOT REQUIRED"
        print(f"{description} (RxCUI={rxcui}, Plan={plan_id})")
        print(f"  Prior Authorization: {status}")
        
        if required:
            pa = client.get_prior_auth_details(rxcui, plan_id)
            if pa:
                print(f"  Turnaround: {pa.turnaround_days} days")
                print(f"  Criteria: {', '.join(pa.criteria[:2])}...")
        print()
    
    print("\nExample 2: Get all PAs for CGHS")
    print("-" * 80)
    cghs_pas = client.get_all_prior_auths_for_plan("CGHS")
    print(f"Total PAs for CGHS: {len(cghs_pas)}")
    for pa in cghs_pas:
        required_status = "Required" if pa.required else "Not Required"
        print(f"  Drug RxCUI={pa.drug_rxcui}: {required_status}")
    
    print("\n" + "=" * 80)
    print("Integration Notes:")
    print("=" * 80)
    print(INTEGRATION_NOTES)
