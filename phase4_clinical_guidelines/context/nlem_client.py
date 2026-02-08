"""
NLEM Client — National List of Essential Medicines (India)
===========================================================

PHASE 4: Check if drugs are on India's National List of Essential Medicines.

Responsibilities:
- Check NLEM status (is drug on essential medicines list?)
- Get NLEM category (e.g., "Cardiovascular", "Diabetes")
- Track NLEM version/year
- Return FACTUAL data only (no interpretation)

Data source: NLEM 2022 (most recent version)
URL: https://cdsco.gov.in/opencms/opencms/en/Drugs/National-List-of-Essential-Medicines/

DESIGN PRINCIPLE:
This is a LOOKUP service - it checks if a drug is on NLEM.
NO recommendations, NO cost analysis, NO ranking.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from typing import Optional, Dict, List
from dataclasses import dataclass
from ontology.entities import IndiaContext


@dataclass
class NLEMEntry:
    """Represents a drug entry in NLEM."""
    inn_name: str  # WHO International Nonproprietary Name
    nlem_category: str  # e.g., "Cardiovascular", "Diabetes"
    nlem_year: int  # Year of NLEM version (e.g., 2022)
    dosage_forms: List[str]  # e.g., ["tablet", "injection"]
    strengths: Optional[List[str]] = None  # e.g., ["50mg", "100mg"]


class NLEMClient:
    """
    Client to check National List of Essential Medicines (India).
    
    This is a FACT-CHECK service:
    - Is drug X on NLEM? → Yes/No
    - What category? → "Cardiovascular"
    - What year? → 2022
    
    NO interpretations like "affordable" or "recommended".
    """
    
    def __init__(self):
        """Initialize with NLEM 2022 data."""
        self.nlem_version = 2022
        self.nlem_data: Dict[str, NLEMEntry] = {}
        self._load_nlem_data()
    
    def _load_nlem_data(self) -> None:
        """
        Load NLEM 2022 data.
        
        NOTE: This is initial sample data for common cardiovascular/diabetes drugs.
        In Phase 4b (Data Ingestion), we'll load the full NLEM list from source.
        """
        # Sample NLEM 2022 entries (cardiovascular & diabetes drugs)
        sample_nlem = [
            # Beta-blockers
            NLEMEntry(
                inn_name="metoprolol",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["25mg", "50mg", "100mg"]
            ),
            NLEMEntry(
                inn_name="atenolol",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["25mg", "50mg", "100mg"]
            ),
            NLEMEntry(
                inn_name="bisoprolol",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["2.5mg", "5mg", "10mg"]
            ),
            
            # ACE Inhibitors
            NLEMEntry(
                inn_name="enalapril",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["2.5mg", "5mg"]
            ),
            NLEMEntry(
                inn_name="lisinopril",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["5mg", "10mg"]
            ),
            
            # ARBs
            NLEMEntry(
                inn_name="losartan",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["25mg", "50mg"]
            ),
            NLEMEntry(
                inn_name="telmisartan",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["20mg", "40mg", "80mg"]
            ),
            
            # Calcium Channel Blockers
            NLEMEntry(
                inn_name="amlodipine",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["5mg", "10mg"]
            ),
            
            # Diabetes
            NLEMEntry(
                inn_name="metformin",
                nlem_category="Medicines for Diabetes",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["500mg", "850mg", "1000mg"]
            ),
            NLEMEntry(
                inn_name="glibenclamide",
                nlem_category="Medicines for Diabetes",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["2.5mg", "5mg"]
            ),
            NLEMEntry(
                inn_name="insulin human",
                nlem_category="Medicines for Diabetes",
                nlem_year=2022,
                dosage_forms=["injection"],
                strengths=["40 IU/ml", "100 IU/ml"]
            ),
            
            # Statins
            NLEMEntry(
                inn_name="atorvastatin",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["10mg", "20mg", "40mg"]
            ),
            NLEMEntry(
                inn_name="simvastatin",
                nlem_category="Cardiovascular Medicines",
                nlem_year=2022,
                dosage_forms=["tablet"],
                strengths=["10mg", "20mg", "40mg"]
            ),
        ]
        
        # Index by INN name (lowercase for case-insensitive lookup)
        for entry in sample_nlem:
            self.nlem_data[entry.inn_name.lower()] = entry
    
    def check_nlem_status(self, inn_name: str) -> Optional[NLEMEntry]:
        """
        Check if a drug is on NLEM.
        
        Args:
            inn_name: WHO International Nonproprietary Name
            
        Returns:
            NLEMEntry if found, None otherwise
        """
        return self.nlem_data.get(inn_name.lower())
    
    def is_on_nlem(self, inn_name: str) -> bool:
        """
        Simple yes/no check: Is drug on NLEM?
        
        Args:
            inn_name: WHO International Nonproprietary Name
            
        Returns:
            True if on NLEM, False otherwise
        """
        return inn_name.lower() in self.nlem_data
    
    def create_india_context(self, drug_rxcui: str, inn_name: str) -> Optional[IndiaContext]:
        """
        Create IndiaContext entity for a drug based on NLEM data.
        
        Args:
            drug_rxcui: RxNorm RxCUI
            inn_name: WHO International Nonproprietary Name
            
        Returns:
            IndiaContext entity if drug is on NLEM, None otherwise
        """
        nlem_entry = self.check_nlem_status(inn_name)
        
        if not nlem_entry:
            # Drug not on NLEM - return minimal context
            return IndiaContext(
                context_id=IndiaContext.generate_id(drug_rxcui),
                drug_rxcui=drug_rxcui,
                is_on_nlem=False
            )
        
        # Drug is on NLEM - create context with NLEM details
        return IndiaContext(
            context_id=IndiaContext.generate_id(drug_rxcui),
            drug_rxcui=drug_rxcui,
            is_on_nlem=True,
            nlem_year=nlem_entry.nlem_year,
            nlem_category=nlem_entry.nlem_category,
            metadata={
                "dosage_forms": nlem_entry.dosage_forms,
                "strengths": nlem_entry.strengths
            }
        )
    
    def get_nlem_category(self, inn_name: str) -> Optional[str]:
        """Get NLEM category for a drug (e.g., 'Cardiovascular Medicines')."""
        entry = self.check_nlem_status(inn_name)
        return entry.nlem_category if entry else None
    
    def get_drugs_by_category(self, category: str) -> List[str]:
        """
        Get all drugs in a NLEM category.
        
        Args:
            category: NLEM category (e.g., "Cardiovascular Medicines")
            
        Returns:
            List of INN names
        """
        return [
            entry.inn_name
            for entry in self.nlem_data.values()
            if entry.nlem_category.lower() == category.lower()
        ]
    
    def get_all_categories(self) -> List[str]:
        """Get all unique NLEM categories."""
        return list(set(entry.nlem_category for entry in self.nlem_data.values()))


# Demo usage
if __name__ == "__main__":
    client = NLEMClient()
    
    print("=" * 80)
    print("NLEM Client — National List of Essential Medicines (India)")
    print("=" * 80)
    print(f"\nNLEM Version: {client.nlem_version}")
    print(f"Loaded entries: {len(client.nlem_data)}")
    
    # Test drugs
    test_drugs = [
        ("6918", "metoprolol"),  # On NLEM
        ("18631", "atenolol"),   # On NLEM
        ("6809", "metformin"),   # On NLEM
        ("321988", "empagliflozin"),  # NOT on NLEM (newer drug)
    ]
    
    print("\n" + "=" * 80)
    print("NLEM Status Checks")
    print("=" * 80)
    
    for rxcui, inn_name in test_drugs:
        print(f"\n{inn_name.upper()} (RxCUI: {rxcui})")
        print("-" * 40)
        
        is_on_nlem = client.is_on_nlem(inn_name)
        print(f"On NLEM: {is_on_nlem}")
        
        if is_on_nlem:
            entry = client.check_nlem_status(inn_name)
            print(f"Category: {entry.nlem_category}")
            print(f"Year: {entry.nlem_year}")
            print(f"Dosage forms: {', '.join(entry.dosage_forms)}")
            if entry.strengths:
                print(f"Strengths: {', '.join(entry.strengths)}")
            
            # Create IndiaContext
            context = client.create_india_context(rxcui, inn_name)
            print(f"\nIndiaContext ID: {context.context_id}")
            print(f"NLEM Status: {context.is_on_nlem}")
            print(f"NLEM Category: {context.nlem_category}")
    
    print("\n" + "=" * 80)
    print("NLEM Categories")
    print("=" * 80)
    categories = client.get_all_categories()
    for category in sorted(categories):
        drugs = client.get_drugs_by_category(category)
        print(f"\n{category} ({len(drugs)} drugs)")
        print(f"  {', '.join(drugs)}")
