"""
Insurance Plan Client (Phase 6 - Administrative/Financial Ingestion)
=====================================================================

Client for querying and ingesting insurance plan data:
- CGHS (Central Government Health Scheme)
- ECHS (Ex-Servicemen Contributory Health Scheme)
- PM-JAY (Ayushman Bharat Pradhan Mantri Jan Arogya Yojana)
- State government schemes
- Private insurance plans

Data Sources:
- Government formulary lists (PDF/Excel parsing)
- Public APIs (when available)
- CSV files with drug coverage mappings

Current Status: Ingestion framework ready + placeholder data
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Optional, List, Dict, Any, Set
import csv
from datetime import datetime
from ontology.entities import InsurancePlan


class InsurancePlanClient:
    """
    Client for querying and ingesting insurance plans and coverage.
    
    Supports:
    - Plan lookup by ID
    - Coverage checking for drugs
    - Batch ingestion from CSV files
    - Formulary management
    """
    
    def __init__(self, use_cache: bool = True):
        """
        Initialize insurance plan client.
        
        Args:
            use_cache: Whether to use cached placeholder data
        """
        self.use_cache = use_cache
        self.placeholder_plans = self._get_placeholder_plans()
        
        # Cache for ingested plans
        self.ingested_plans: Dict[str, InsurancePlan] = {}
        
        # Drug coverage index: rxcui -> set of plan_ids
        self.coverage_index: Dict[str, Set[str]] = {}
    
    def get_plan_by_id(self, plan_id: str) -> Optional[InsurancePlan]:
        """
        Get insurance plan by ID.
        
        Args:
            plan_id: Plan identifier
        
        Returns:
            InsurancePlan if found
        """
        # Check ingested plans first
        if plan_id in self.ingested_plans:
            return self.ingested_plans[plan_id]
        
        # Fall back to placeholder data
        if self.use_cache and plan_id in self.placeholder_plans:
            return self.placeholder_plans[plan_id]
        
        return None
    
    def get_government_schemes(self) -> List[InsurancePlan]:
        """
        Get all government insurance schemes.
        
        Returns:
            List of government insurance plans
        """
        all_plans = list(self.ingested_plans.values())
        
        if self.use_cache:
            all_plans.extend(self.placeholder_plans.values())
        
        return [plan for plan in all_plans if plan.is_government_scheme()]
    
    def check_coverage(self, plan_id: str, drug_rxcui: str) -> bool:
        """
        Check if a drug is covered by an insurance plan.
        
        Args:
            plan_id: Insurance plan ID
            drug_rxcui: Drug RxCUI
        
        Returns:
            True if covered, False otherwise
        """
        plan = self.get_plan_by_id(plan_id)
        if not plan or not plan.formulary_list:
            return False
        return drug_rxcui in plan.formulary_list
    
    def get_plans_covering_drug(self, drug_rxcui: str) -> List[InsurancePlan]:
        """
        Get all insurance plans that cover a specific drug.
        
        Args:
            drug_rxcui: Drug RxCUI
        
        Returns:
            List of InsurancePlan objects that cover the drug
        """
        covering_plans = []
        
        # Check coverage index first (fast lookup)
        if drug_rxcui in self.coverage_index:
            for plan_id in self.coverage_index[drug_rxcui]:
                plan = self.get_plan_by_id(plan_id)
                if plan:
                    covering_plans.append(plan)
        else:
            # Fall back to checking all plans
            all_plans = list(self.ingested_plans.values())
            if self.use_cache:
                all_plans.extend(self.placeholder_plans.values())
            
            for plan in all_plans:
                if plan.formulary_list and drug_rxcui in plan.formulary_list:
                    covering_plans.append(plan)
        
        return covering_plans
    
    def ingest_plan(self, plan_data: Dict[str, Any]) -> InsurancePlan:
        """
        Ingest a single insurance plan.
        
        Args:
            plan_data: Dictionary with plan information
                      {plan_id, plan_name, plan_type, country, coverage_tier, 
                       formulary_list, metadata}
        
        Returns:
            InsurancePlan object
        """
        plan = InsurancePlan(
            plan_id=plan_data['plan_id'],
            plan_name=plan_data['plan_name'],
            plan_type=plan_data.get('plan_type', 'unknown'),
            country=plan_data.get('country', 'India'),
            coverage_tier=plan_data.get('coverage_tier', 'basic'),
            formulary_list=plan_data.get('formulary_list', []),
            metadata=plan_data.get('metadata', {})
        )
        
        # Store in cache
        self.ingested_plans[plan.plan_id] = plan
        
        # Update coverage index
        for rxcui in plan.formulary_list:
            if rxcui not in self.coverage_index:
                self.coverage_index[rxcui] = set()
            self.coverage_index[rxcui].add(plan.plan_id)
        
        return plan
    
    def ingest_from_csv(self, csv_path: str) -> int:
        """
        Ingest insurance plans from a CSV file.
        
        Expected CSV format:
        plan_id,plan_name,plan_type,country,coverage_tier,formulary_list
        
        Where formulary_list is a semicolon-separated list of RxCUIs.
        
        Args:
            csv_path: Path to CSV file
        
        Returns:
            Number of plans ingested
        """
        count = 0
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        # Parse formulary list
                        formulary_str = row.get('formulary_list', '')
                        formulary_list = [
                            rxcui.strip() 
                            for rxcui in formulary_str.split(';') 
                            if rxcui.strip()
                        ]
                        
                        plan_data = {
                            'plan_id': row['plan_id'],
                            'plan_name': row['plan_name'],
                            'plan_type': row.get('plan_type', 'unknown'),
                            'country': row.get('country', 'India'),
                            'coverage_tier': row.get('coverage_tier', 'basic'),
                            'formulary_list': formulary_list,
                            'metadata': {}
                        }
                        
                        self.ingest_plan(plan_data)
                        count += 1
                    
                    except Exception as e:
                        print(f"Error ingesting plan {row.get('plan_id')}: {e}")
        
        except Exception as e:
            print(f"Error reading CSV file: {e}")
        
        return count
    
    def add_drug_to_formulary(self, plan_id: str, drug_rxcui: str) -> bool:
        """
        Add a drug to an insurance plan's formulary.
        
        Args:
            plan_id: Insurance plan ID
            drug_rxcui: Drug RxCUI to add
        
        Returns:
            True if added successfully, False otherwise
        """
        plan = self.get_plan_by_id(plan_id)
        if not plan:
            return False
        
        if drug_rxcui not in plan.formulary_list:
            plan.formulary_list.append(drug_rxcui)
            
            # Update coverage index
            if drug_rxcui not in self.coverage_index:
                self.coverage_index[drug_rxcui] = set()
            self.coverage_index[drug_rxcui].add(plan_id)
        
        return True
    
    def remove_drug_from_formulary(self, plan_id: str, drug_rxcui: str) -> bool:
        """
        Remove a drug from an insurance plan's formulary.
        
        Args:
            plan_id: Insurance plan ID
            drug_rxcui: Drug RxCUI to remove
        
        Returns:
            True if removed successfully, False otherwise
        """
        plan = self.get_plan_by_id(plan_id)
        if not plan:
            return False
        
        if drug_rxcui in plan.formulary_list:
            plan.formulary_list.remove(drug_rxcui)
            
            # Update coverage index
            if drug_rxcui in self.coverage_index and plan_id in self.coverage_index[drug_rxcui]:
                self.coverage_index[drug_rxcui].remove(plan_id)
        
        return True
    
    def _get_placeholder_plans(self) -> dict:
        """
        Get placeholder insurance plans.
        
        These are EXAMPLES only - not real data.
        Replace with actual database queries in production.
        """
        return {
            "CGHS": InsurancePlan(
                plan_id="CGHS",
                plan_name="Central Government Health Scheme",
                plan_type="government",
                country="India",
                coverage_tier="comprehensive",
                formulary_list=["198440", "197361", "153165"],  # Example RxCUIs
                metadata={
                    "beneficiaries": "Central Government employees",
                    "website": "https://cghs.gov.in/",
                    "coverage": "Inpatient, outpatient, drugs"
                }
            ),
            "PMJAY": InsurancePlan(
                plan_id="PMJAY",
                plan_name="Ayushman Bharat PM-JAY",
                plan_type="government",
                country="India",
                coverage_tier="basic",
                formulary_list=["198440", "153165"],
                metadata={
                    "beneficiaries": "Bottom 40% families",
                    "coverage_amount": "₹5 lakh per family per year",
                    "website": "https://pmjay.gov.in/"
                }
            ),
            "ECHS": InsurancePlan(
                plan_id="ECHS",
                plan_name="Ex-Servicemen Contributory Health Scheme",
                plan_type="government",
                country="India",
                coverage_tier="comprehensive",
                formulary_list=["198440", "197361", "153165"],
                metadata={
                    "beneficiaries": "Ex-servicemen and their dependents",
                    "website": "https://echs.gov.in/"
                }
            ),
            "PRIVATE_BASIC": InsurancePlan(
                plan_id="PRIVATE_BASIC",
                plan_name="Private Insurance - Basic Plan",
                plan_type="private",
                country="India",
                coverage_tier="basic",
                formulary_list=["198440"],
                metadata={
                    "note": "Generic placeholder for private insurance"
                }
            ),
        }


# Future integration notes
INTEGRATION_NOTES = """
=============================================================================
Insurance Plan Integration - Future Implementation Guide
=============================================================================

Government Schemes to Integrate:
---------------------------------

1. CGHS (Central Government Health Scheme)
   - Coverage: Central Government employees & pensioners
   - Website: https://cghs.gov.in/
   - Data: Formulary list, empaneled hospitals
   - Format: PDF lists (need parsing)

2. PM-JAY (Ayushman Bharat)
   - Coverage: Bottom 40% economically vulnerable families
   - Website: https://pmjay.gov.in/
   - Coverage: ₹5 lakh per family per year
   - Data: Package rates, empaneled hospitals
   - API: Check if API available

3. ECHS (Ex-Servicemen Contributory Health Scheme)
   - Coverage: Ex-servicemen and dependents
   - Website: https://echs.gov.in/
   - Data: Formulary, polyclinics
   - Format: PDF lists

4. State Government Schemes
   - Examples: 
     - Karnataka: Vajpayee Arogyashri
     - Tamil Nadu: Chief Minister's Comprehensive Health Insurance Scheme
     - Rajasthan: Bhamashah Swasthya Bima Yojana
   - Each state has different formulary and coverage

5. Private Insurance
   - Major players: ICICI Lombard, Star Health, Max Bupa, etc.
   - Data: Need partnerships or public formulary data
   - Variability: Each plan has different formulary

Implementation Steps:
---------------------

1. Download formulary lists from government websites
2. Parse PDF/Excel files
3. Map drug names to RxCUI
4. Create InsurancePlan entities
5. Link to Drug entities using covered_by predicate
6. Create PriorAuthorization entities where applicable

Example Queries After Integration:
-----------------------------------

Query 1: Which government schemes cover this drug?
```cypher
MATCH (drug:Drug {rxcui: "198440"})<-[:covers]-(plan:InsurancePlan)
WHERE plan.plan_type = "government"
RETURN plan.plan_name, plan.coverage_tier
```

Query 2: What drugs are covered by CGHS?
```cypher
MATCH (plan:InsurancePlan {plan_id: "CGHS"})-[:covers]->(drug:Drug)
RETURN drug.inn_name, drug.rxcui
```

Query 3: Compare coverage across plans
```cypher
MATCH (drug:Drug)<-[:covers]-(plan:InsurancePlan)
WHERE drug.inn_name = "metformin"
RETURN plan.plan_name, plan.plan_type, plan.coverage_tier
```

Graph Pattern:
--------------

Drug (rxcui=198440)
  |
  |<--- covers --- InsurancePlan (CGHS)
  |<--- covers --- InsurancePlan (PMJAY)
  |<--- covers --- InsurancePlan (ECHS)
  |
  |--- requires_prior_auth ---> PriorAuthorization (pa_198440_CGHS)

Data Quality Considerations:
-----------------------------

1. Formulary Updates: Government formularies change periodically
2. Drug Name Variations: Same drug may have different names in lists
3. RxCUI Mapping: Indian drug names need mapping to RxNorm
4. Coverage Rules: Complex rules (age, indication, comorbidity)
5. Prior Authorization: Not all covered drugs are freely available

"""


if __name__ == "__main__":
    print("=" * 80)
    print("Insurance Plan Client - Phase 6 Future-Proofing Hook")
    print("=" * 80)
    
    print("\nCurrent Status: PLACEHOLDER ONLY")
    print("This client demonstrates the ontology structure.")
    print("Real data ingestion not yet implemented.\n")
    
    client = InsurancePlanClient()
    
    print("Example 1: Get government schemes")
    print("-" * 80)
    schemes = client.get_government_schemes()
    for plan in schemes:
        print(f"Plan: {plan.plan_name}")
        print(f"  ID: {plan.plan_id}")
        print(f"  Type: {plan.plan_type}")
        print(f"  Coverage: {plan.coverage_tier}")
        print(f"  Formulary Size: {len(plan.formulary_list)} drugs")
        print()
    
    print("Example 2: Check drug coverage")
    print("-" * 80)
    drug_rxcui = "198440"
    for plan_id in ["CGHS", "PMJAY", "PRIVATE_BASIC"]:
        covered = client.check_coverage(plan_id, drug_rxcui)
        status = "✅ Covered" if covered else "❌ Not Covered"
        print(f"{plan_id}: {status}")
    
    print("\n" + "=" * 80)
    print("Integration Notes:")
    print("=" * 80)
    print(INTEGRATION_NOTES)
