"""
CDSCO Client - Central Drugs Standard Control Organisation
===========================================================

PHASE 5: India Regulatory Anchoring

Queries drug approval status from CDSCO (India's FDA equivalent).

Graph Pattern:
    [DrugMolecule:metoprolol]
      → has_regulatory_status → [Approval:india_6918_cdsco]
      
    [Approval:india_6918_cdsco]
      ├── country = "India"
      ├── regulatory_agency = "CDSCO"
      ├── status = "approved"
      ├── approved_indications = ["hypertension", "angina", "heart failure"]
      └── restricted_indications = []

NO duplication of Drug nodes - just add regulatory edges.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime

# Import ontology
from ontology.entities import Approval, DrugMolecule


@dataclass
class CDSCODrugEntry:
    """Raw CDSCO drug entry data."""
    drug_name: str  # INN name
    rxcui: Optional[str]  # RxNorm RxCUI (if mapped)
    approval_status: str  # "approved", "withdrawn", "restricted"
    approval_date: Optional[str]
    approved_indications: List[str]
    restricted_indications: List[str]
    formulations: List[str]  # tablet, injection, etc.
    schedule: Optional[str]  # Schedule H, H1, X, etc.
    special_warnings: List[str]


class CDSCOClient:
    """
    Client for CDSCO (Central Drugs Standard Control Organisation) data.
    
    PHASE 5: India Regulatory Anchoring
    
    Data sources:
    - CDSCO website: https://cdsco.gov.in/
    - Indian Drug Database
    - Schedule classifications
    
    Design principle: Same DrugMolecule, different Approval nodes per country.
    """
    
    def __init__(self):
        """Initialize with sample CDSCO data."""
        self.cdsco_data: Dict[str, CDSCODrugEntry] = {}
        self._load_sample_data()
    
    def _load_sample_data(self) -> None:
        """
        Load sample CDSCO approval data.
        
        NOTE: This is SAMPLE data for demonstration.
        In production:
        - Scrape CDSCO website
        - Query Indian Drug Database
        - Parse Schedule classification documents
        """
        
        sample_drugs = [
            CDSCODrugEntry(
                drug_name="metoprolol",
                rxcui="6918",
                approval_status="approved",
                approval_date="1995-03-15",
                approved_indications=[
                    "hypertension",
                    "angina pectoris",
                    "myocardial infarction",
                    "heart failure",
                    "arrhythmias"
                ],
                restricted_indications=[],
                formulations=["tablet", "injection"],
                schedule="H",  # Schedule H (prescription only)
                special_warnings=["Avoid abrupt withdrawal", "Monitor heart rate"]
            ),
            CDSCODrugEntry(
                drug_name="atenolol",
                rxcui="1202",
                approval_status="approved",
                approval_date="1992-06-10",
                approved_indications=[
                    "hypertension",
                    "angina pectoris",
                    "myocardial infarction"
                ],
                restricted_indications=[],
                formulations=["tablet"],
                schedule="H",
                special_warnings=["Not for use in asthma", "Monitor heart rate"]
            ),
            CDSCODrugEntry(
                drug_name="amlodipine",
                rxcui="17767",
                approval_status="approved",
                approval_date="1998-02-20",
                approved_indications=[
                    "hypertension",
                    "angina pectoris",
                    "coronary artery disease"
                ],
                restricted_indications=[],
                formulations=["tablet"],
                schedule="H",
                special_warnings=[]
            ),
            CDSCODrugEntry(
                drug_name="enalapril",
                rxcui="3827",
                approval_status="approved",
                approval_date="1996-08-12",
                approved_indications=[
                    "hypertension",
                    "heart failure",
                    "left ventricular dysfunction"
                ],
                restricted_indications=[],
                formulations=["tablet"],
                schedule="H",
                special_warnings=["Monitor renal function", "Avoid in pregnancy"]
            ),
            CDSCODrugEntry(
                drug_name="losartan",
                rxcui="52175",
                approval_status="approved",
                approval_date="2000-05-18",
                approved_indications=[
                    "hypertension",
                    "diabetic nephropathy",
                    "heart failure"
                ],
                restricted_indications=[],
                formulations=["tablet"],
                schedule="H",
                special_warnings=["Avoid in pregnancy"]
            ),
            CDSCODrugEntry(
                drug_name="metformin",
                rxcui="6809",
                approval_status="approved",
                approval_date="1994-11-05",
                approved_indications=[
                    "type 2 diabetes mellitus"
                ],
                restricted_indications=["renal impairment (severe)", "liver disease"],
                formulations=["tablet", "extended-release tablet"],
                schedule="H",
                special_warnings=[
                    "Risk of lactic acidosis",
                    "Monitor renal function",
                    "Withhold before surgery/contrast procedures"
                ]
            ),
            CDSCODrugEntry(
                drug_name="atorvastatin",
                rxcui="83367",
                approval_status="approved",
                approval_date="2002-01-15",
                approved_indications=[
                    "hypercholesterolemia",
                    "prevention of cardiovascular disease"
                ],
                restricted_indications=["pregnancy", "lactation", "active liver disease"],
                formulations=["tablet"],
                schedule="H",
                special_warnings=["Monitor liver enzymes", "Risk of myopathy"]
            ),
            CDSCODrugEntry(
                drug_name="aspirin",
                rxcui="1191",
                approval_status="approved",
                approval_date="1970-01-01",  # Very old approval
                approved_indications=[
                    "pain relief",
                    "fever",
                    "inflammation",
                    "cardiovascular prevention"
                ],
                restricted_indications=["children with viral infections (Reye's syndrome risk)"],
                formulations=["tablet", "dispersible tablet", "enteric-coated tablet"],
                schedule=None,  # OTC (over-the-counter)
                special_warnings=["GI bleeding risk", "Not for children with fever"]
            ),
            CDSCODrugEntry(
                drug_name="insulin",
                rxcui="5856",
                approval_status="approved",
                approval_date="1985-03-20",
                approved_indications=[
                    "type 1 diabetes mellitus",
                    "type 2 diabetes mellitus"
                ],
                restricted_indications=[],
                formulations=["injection", "pre-filled pen"],
                schedule="H1",  # Schedule H1 (stricter prescription requirements)
                special_warnings=[
                    "Risk of hypoglycemia",
                    "Proper injection technique required",
                    "Storage at 2-8°C"
                ]
            ),
            CDSCODrugEntry(
                drug_name="tramadol",
                rxcui="10689",
                approval_status="restricted",
                approval_date="1998-07-15",
                approved_indications=[
                    "moderate to severe pain"
                ],
                restricted_indications=["pediatric use"],
                formulations=["tablet", "capsule", "injection"],
                schedule="H1",  # Strict prescription control
                special_warnings=[
                    "Risk of dependence",
                    "Respiratory depression risk",
                    "Seizure risk"
                ]
            ),
        ]
        
        # Index by INN name (lowercase)
        for drug in sample_drugs:
            self.cdsco_data[drug.drug_name.lower()] = drug
    
    def get_approval_status(self, inn_name: str) -> Optional[CDSCODrugEntry]:
        """
        Get CDSCO approval status for a drug.
        
        Args:
            inn_name: INN drug name
            
        Returns:
            CDSCODrugEntry or None if not found
        """
        return self.cdsco_data.get(inn_name.lower())
    
    def create_approval_entity(self, inn_name: str) -> Optional[Approval]:
        """
        Create Approval entity from CDSCO data.
        
        Args:
            inn_name: INN drug name
            
        Returns:
            Approval entity or None if drug not found
        """
        cdsco_entry = self.get_approval_status(inn_name)
        if not cdsco_entry or not cdsco_entry.rxcui:
            return None
        
        # Generate canonical approval ID
        approval_id = Approval.generate_id("India", cdsco_entry.rxcui, "CDSCO")
        
        # Add schedule info to special warnings if present
        special_warnings = list(cdsco_entry.special_warnings)
        if cdsco_entry.schedule:
            special_warnings.insert(0, f"Schedule {cdsco_entry.schedule} drug (prescription required)")
        
        approval = Approval(
            approval_id=approval_id,
            drug_rxcui=cdsco_entry.rxcui,
            country="India",
            regulatory_agency="CDSCO",
            status=cdsco_entry.approval_status,
            approval_date=cdsco_entry.approval_date,
            approved_indications=cdsco_entry.approved_indications,
            restricted_indications=cdsco_entry.restricted_indications,
            special_warnings=special_warnings if special_warnings else None,
            formulations_approved=cdsco_entry.formulations,
            metadata={
                "schedule": cdsco_entry.schedule,
                "source": "CDSCO"
            }
        )
        
        return approval
    
    def is_approved_in_india(self, inn_name: str) -> bool:
        """Check if drug is approved by CDSCO."""
        entry = self.get_approval_status(inn_name)
        return entry is not None and entry.approval_status == "approved"
    
    def is_restricted(self, inn_name: str) -> bool:
        """Check if drug has restrictions in India."""
        entry = self.get_approval_status(inn_name)
        if not entry:
            return False
        return entry.approval_status == "restricted" or bool(entry.restricted_indications)
    
    def get_schedule(self, inn_name: str) -> Optional[str]:
        """
        Get drug schedule classification.
        
        Schedules in India:
        - None (OTC)
        - H: Prescription only
        - H1: Strict prescription control (narcotics, psychotropics)
        - X: Banned
        """
        entry = self.get_approval_status(inn_name)
        return entry.schedule if entry else None
    
    def get_all_approved_drugs(self) -> List[str]:
        """Get list of all drugs approved by CDSCO."""
        return [
            drug.drug_name 
            for drug in self.cdsco_data.values() 
            if drug.approval_status == "approved"
        ]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get CDSCO database statistics."""
        total = len(self.cdsco_data)
        approved = sum(1 for d in self.cdsco_data.values() if d.approval_status == "approved")
        restricted = sum(1 for d in self.cdsco_data.values() if d.approval_status == "restricted")
        
        schedule_counts = {}
        for drug in self.cdsco_data.values():
            sched = drug.schedule or "OTC"
            schedule_counts[sched] = schedule_counts.get(sched, 0) + 1
        
        return {
            "total_drugs": total,
            "approved": approved,
            "restricted": restricted,
            "by_schedule": schedule_counts,
            "agency": "CDSCO (Central Drugs Standard Control Organisation)"
        }


# Demo usage
if __name__ == "__main__":
    cdsco = CDSCOClient()
    
    print("=" * 80)
    print("CDSCO Client - India Regulatory Anchoring")
    print("=" * 80)
    print("\nCentral Drugs Standard Control Organisation (India's FDA)")
    
    stats = cdsco.get_statistics()
    print(f"\n📊 Statistics:")
    print(f"  Total drugs: {stats['total_drugs']}")
    print(f"  Approved: {stats['approved']}")
    print(f"  Restricted: {stats['restricted']}")
    print(f"\n  By Schedule:")
    for schedule, count in stats['by_schedule'].items():
        print(f"    {schedule}: {count} drugs")
    
    print("\n" + "=" * 80)
    print("Example: Metoprolol Approval Status")
    print("=" * 80)
    
    entry = cdsco.get_approval_status("metoprolol")
    if entry:
        print(f"\n  Drug: {entry.drug_name}")
        print(f"  RxCUI: {entry.rxcui}")
        print(f"  Status: {entry.approval_status}")
        print(f"  Approval date: {entry.approval_date}")
        print(f"  Schedule: {entry.schedule}")
        print(f"\n  Approved indications:")
        for indication in entry.approved_indications:
            print(f"    • {indication}")
        print(f"\n  Formulations:")
        for form in entry.formulations:
            print(f"    • {form}")
        if entry.special_warnings:
            print(f"\n  Special warnings:")
            for warning in entry.special_warnings:
                print(f"    ⚠️  {warning}")
    
    print("\n" + "=" * 80)
    print("Create Approval Entity")
    print("=" * 80)
    
    approval = cdsco.create_approval_entity("metoprolol")
    if approval:
        print(f"\n  Approval ID: {approval.approval_id}")
        print(f"  Country: {approval.country}")
        print(f"  Agency: {approval.regulatory_agency}")
        print(f"  Status: {approval.status}")
        print(f"  Drug RxCUI: {approval.drug_rxcui}")
        print(f"\n  Is approved? {approval.is_approved()}")
        print(f"  Is restricted? {approval.is_restricted()}")
    
    print("\n" + "=" * 80)
    print("Restricted Drug Example: Tramadol")
    print("=" * 80)
    
    tramadol = cdsco.get_approval_status("tramadol")
    if tramadol:
        print(f"\n  Drug: {tramadol.drug_name}")
        print(f"  Status: {tramadol.approval_status}")
        print(f"  Schedule: {tramadol.schedule} (strict control)")
        print(f"\n  Restricted indications:")
        for indication in tramadol.restricted_indications:
            print(f"    ❌ {indication}")
        print(f"\n  Special warnings:")
        for warning in tramadol.special_warnings:
            print(f"    ⚠️  {warning}")
    
    print("\n" + "=" * 80)
    print("Graph Pattern")
    print("=" * 80)
    print("""
[DrugMolecule:metoprolol (RxCUI:6918)]
  ↓ has_regulatory_status
[Approval:india_6918_cdsco]
  ├── country: India
  ├── agency: CDSCO
  ├── status: approved
  ├── approved_indications: ["hypertension", "angina", ...]
  ├── schedule: H (prescription only)
  └── special_warnings: ["Avoid abrupt withdrawal", ...]

DESIGN PRINCIPLE: Same Drug node, different Approval nodes per country.
NO duplication of DrugMolecule entities.
""")
    
    print("\n" + "=" * 80)
    print("Data Sources for Production")
    print("=" * 80)
    print("""
To use real CDSCO data:
1. CDSCO Website: https://cdsco.gov.in/
   - Drug approval database
   - Schedule classifications

2. Indian Drug Index:
   - Monthly updates from CDSCO
   - List of approved drugs

3. CDSCO Gazette Notifications:
   - New approvals
   - Schedule changes
   - Drug bans/restrictions

NOTE: Scraping may require compliance with CDSCO terms of use.
""")
