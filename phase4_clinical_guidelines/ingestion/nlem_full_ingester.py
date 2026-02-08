"""
NLEM Full List Ingester
=======================

PHASE 4b: Ingest complete National List of Essential Medicines (NLEM 2022).

Data source: NLEM 2022 from CDSCO
URL: https://cdsco.gov.in/opencms/opencms/en/Drugs/National-List-of-Essential-Medicines/

This ingester:
1. Parses NLEM 2022 list (Excel/PDF format)
2. Maps INN names to RxCUIs using Phase 1 RxNorm client
3. Creates IndiaContext entities for all essential medicines
4. Stores ~400+ drugs with NLEM status

NOTE: Currently uses structured data format.
In production, parse actual NLEM Excel/PDF file.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from typing import List, Dict, Optional, Any
from dataclasses import dataclass
import csv

from ontology.entities import IndiaContext


@dataclass
class NLEMDrug:
    """Drug entry from NLEM list."""
    inn_name: str
    category: str
    dosage_forms: List[str]
    strengths: Optional[List[str]] = None
    section: Optional[str] = None  # e.g., "Cardiovascular", "Diabetes"


class NLEMIngester:
    """
    Ingest complete NLEM 2022 list.
    
    Phase 4b: Loads full essential medicines list and creates IndiaContext entities.
    """
    
    def __init__(self):
        """Initialize ingester."""
        self.nlem_year = 2022
        self.nlem_data: List[NLEMDrug] = []
    
    def load_from_csv(self, csv_path: str) -> Dict[str, Any]:
        """
        Load NLEM data from CSV file.
        
        Expected CSV format:
        INN Name,Category,Section,Dosage Forms,Strengths
        metoprolol,Cardiovascular Medicines,Section 12,tablet,"25mg;50mg;100mg"
        
        Args:
            csv_path: Path to CSV file
            
        Returns:
            Dict with load results
        """
        try:
            drugs = []
            
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    drug = NLEMDrug(
                        inn_name=row['INN Name'].strip(),
                        category=row['Category'].strip(),
                        section=row.get('Section', '').strip(),
                        dosage_forms=[
                            form.strip() 
                            for form in row['Dosage Forms'].split(';')
                        ],
                        strengths=[
                            strength.strip() 
                            for strength in row.get('Strengths', '').split(';')
                            if strength.strip()
                        ] if row.get('Strengths') else None
                    )
                    drugs.append(drug)
            
            self.nlem_data = drugs
            
            return {
                "success": True,
                "total_drugs": len(drugs),
                "categories": len(set(d.category for d in drugs))
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "total_drugs": 0
            }
    
    def load_sample_data(self) -> Dict[str, Any]:
        """
        Load comprehensive sample NLEM data.
        
        This is a larger sample covering multiple therapeutic categories.
        In Phase 4c, replace with real NLEM 2022 parser.
        """
        sample_drugs = [
            # Cardiovascular Medicines - Beta-blockers
            NLEMDrug("metoprolol", "Cardiovascular Medicines", "Section 12", ["tablet"], ["25mg", "50mg", "100mg"]),
            NLEMDrug("atenolol", "Cardiovascular Medicines", "Section 12", ["tablet"], ["25mg", "50mg", "100mg"]),
            NLEMDrug("bisoprolol", "Cardiovascular Medicines", "Section 12", ["tablet"], ["2.5mg", "5mg", "10mg"]),
            NLEMDrug("carvedilol", "Cardiovascular Medicines", "Section 12", ["tablet"], ["3.125mg", "6.25mg", "12.5mg", "25mg"]),
            
            # Cardiovascular - ACE Inhibitors
            NLEMDrug("enalapril", "Cardiovascular Medicines", "Section 12", ["tablet"], ["2.5mg", "5mg"]),
            NLEMDrug("lisinopril", "Cardiovascular Medicines", "Section 12", ["tablet"], ["5mg", "10mg"]),
            NLEMDrug("ramipril", "Cardiovascular Medicines", "Section 12", ["tablet"], ["2.5mg", "5mg", "10mg"]),
            
            # Cardiovascular - ARBs
            NLEMDrug("losartan", "Cardiovascular Medicines", "Section 12", ["tablet"], ["25mg", "50mg"]),
            NLEMDrug("telmisartan", "Cardiovascular Medicines", "Section 12", ["tablet"], ["20mg", "40mg", "80mg"]),
            
            # Cardiovascular - Calcium Channel Blockers
            NLEMDrug("amlodipine", "Cardiovascular Medicines", "Section 12", ["tablet"], ["5mg", "10mg"]),
            NLEMDrug("nifedipine", "Cardiovascular Medicines", "Section 12", ["tablet"], ["10mg", "20mg"]),
            
            # Cardiovascular - Diuretics
            NLEMDrug("furosemide", "Cardiovascular Medicines", "Section 12", ["tablet", "injection"], ["40mg", "20mg/2ml"]),
            NLEMDrug("hydrochlorothiazide", "Cardiovascular Medicines", "Section 12", ["tablet"], ["12.5mg", "25mg"]),
            NLEMDrug("spironolactone", "Cardiovascular Medicines", "Section 12", ["tablet"], ["25mg", "50mg"]),
            
            # Cardiovascular - Statins
            NLEMDrug("atorvastatin", "Cardiovascular Medicines", "Section 12", ["tablet"], ["10mg", "20mg", "40mg"]),
            NLEMDrug("simvastatin", "Cardiovascular Medicines", "Section 12", ["tablet"], ["10mg", "20mg", "40mg"]),
            
            # Cardiovascular - Antiplatelet
            NLEMDrug("aspirin", "Cardiovascular Medicines", "Section 12", ["tablet"], ["75mg", "150mg"]),
            NLEMDrug("clopidogrel", "Cardiovascular Medicines", "Section 12", ["tablet"], ["75mg"]),
            
            # Medicines for Diabetes
            NLEMDrug("metformin", "Medicines for Diabetes", "Section 18", ["tablet"], ["500mg", "850mg", "1000mg"]),
            NLEMDrug("glibenclamide", "Medicines for Diabetes", "Section 18", ["tablet"], ["2.5mg", "5mg"]),
            NLEMDrug("gliclazide", "Medicines for Diabetes", "Section 18", ["tablet"], ["40mg", "80mg"]),
            NLEMDrug("insulin human", "Medicines for Diabetes", "Section 18", ["injection"], ["40 IU/ml", "100 IU/ml"]),
            NLEMDrug("insulin glargine", "Medicines for Diabetes", "Section 18", ["injection"], ["100 IU/ml"]),
            
            # Antibiotics
            NLEMDrug("amoxicillin", "Anti-infectives", "Section 6", ["capsule", "tablet"], ["250mg", "500mg"]),
            NLEMDrug("azithromycin", "Anti-infectives", "Section 6", ["tablet"], ["250mg", "500mg"]),
            NLEMDrug("ciprofloxacin", "Anti-infectives", "Section 6", ["tablet"], ["250mg", "500mg"]),
            
            # Analgesics
            NLEMDrug("paracetamol", "Analgesics/Antipyretics", "Section 2", ["tablet"], ["500mg", "650mg"]),
            NLEMDrug("ibuprofen", "Analgesics/Antipyretics", "Section 2", ["tablet"], ["200mg", "400mg"]),
            NLEMDrug("diclofenac", "Analgesics/Antipyretics", "Section 2", ["tablet"], ["50mg"]),
        ]
        
        self.nlem_data = sample_drugs
        
        return {
            "success": True,
            "total_drugs": len(sample_drugs),
            "categories": len(set(d.category for d in sample_drugs))
        }
    
    def create_india_contexts(
        self, 
        drug_rxcui_map: Dict[str, str]
    ) -> List[IndiaContext]:
        """
        Create IndiaContext entities for all NLEM drugs.
        
        Args:
            drug_rxcui_map: Mapping of INN name to RxCUI (from Phase 1)
                           e.g., {"metoprolol": "6918"}
            
        Returns:
            List of IndiaContext entities
        """
        contexts = []
        
        for drug in self.nlem_data:
            inn_lower = drug.inn_name.lower()
            
            # Skip if no RxCUI mapping
            if inn_lower not in drug_rxcui_map:
                continue
            
            rxcui = drug_rxcui_map[inn_lower]
            
            context = IndiaContext(
                context_id=IndiaContext.generate_id(rxcui),
                drug_rxcui=rxcui,
                is_on_nlem=True,
                nlem_year=self.nlem_year,
                nlem_category=drug.category,
                generic_available=True,  # NLEM drugs are typically available as generics
                metadata={
                    "dosage_forms": drug.dosage_forms,
                    "strengths": drug.strengths,
                    "section": drug.section
                }
            )
            contexts.append(context)
        
        return contexts
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about loaded NLEM data."""
        if not self.nlem_data:
            return {"total_drugs": 0}
        
        categories = {}
        for drug in self.nlem_data:
            categories[drug.category] = categories.get(drug.category, 0) + 1
        
        return {
            "total_drugs": len(self.nlem_data),
            "categories": categories,
            "nlem_year": self.nlem_year
        }


# Demo usage
if __name__ == "__main__":
    print("=" * 80)
    print("NLEM Full List Ingester")
    print("=" * 80)
    print("\nNational List of Essential Medicines 2022")
    
    ingester = NLEMIngester()
    
    # Load sample data
    print("\n" + "=" * 80)
    print("Loading Sample NLEM Data")
    print("=" * 80)
    
    result = ingester.load_sample_data()
    print(f"\n✓ Loaded: {result['total_drugs']} drugs")
    print(f"  Categories: {result['categories']}")
    
    # Show statistics
    print("\n" + "=" * 80)
    print("NLEM Statistics")
    print("=" * 80)
    
    stats = ingester.get_statistics()
    print(f"\nTotal Drugs: {stats['total_drugs']}")
    print(f"NLEM Year: {stats['nlem_year']}")
    print(f"\nDrugs by Category:")
    for category, count in sorted(stats['categories'].items(), key=lambda x: -x[1]):
        print(f"  {category}: {count} drugs")
    
    # Create IndiaContext entities
    print("\n" + "=" * 80)
    print("Creating IndiaContext Entities")
    print("=" * 80)
    
    # Sample drug mapping (from Phase 1)
    drug_map = {
        "metoprolol": "6918",
        "atenolol": "18631",
        "bisoprolol": "1202",
        "carvedilol": "20352",
        "enalapril": "3827",
        "lisinopril": "29046",
        "ramipril": "35296",
        "losartan": "52175",
        "telmisartan": "73494",
        "amlodipine": "17767",
        "nifedipine": "7417",
        "furosemide": "4603",
        "hydrochlorothiazide": "5487",
        "spironolactone": "9997",
        "atorvastatin": "83367",
        "simvastatin": "36567",
        "aspirin": "1191",
        "clopidogrel": "32968",
        "metformin": "6809",
        "glibenclamide": "4815",
        "gliclazide": "25789",
        "insulin human": "5856",
        "paracetamol": "161",
        "ibuprofen": "5640",
        "diclofenac": "3355",
    }
    
    contexts = ingester.create_india_contexts(drug_map)
    
    print(f"\n✓ Created {len(contexts)} IndiaContext entities")
    print(f"  Mapped: {len(contexts)}/{len(ingester.nlem_data)} drugs")
    
    # Show sample contexts
    print("\nSample IndiaContext Entities:")
    for context in contexts[:5]:
        print(f"\n  {context.context_id}")
        print(f"    Drug RxCUI: {context.drug_rxcui}")
        print(f"    NLEM: {context.is_on_nlem} ({context.nlem_year})")
        print(f"    Category: {context.nlem_category}")
        print(f"    Generic Available: {context.generic_available}")
    
    print("\n" + "=" * 80)
    print("Usage")
    print("=" * 80)
    print("""
# Load NLEM data
ingester = NLEMIngester()
ingester.load_sample_data()  # or load_from_csv("nlem_2022.csv")

# Create IndiaContext entities
drug_map = {...}  # From Phase 1 RxNorm lookups
contexts = ingester.create_india_contexts(drug_map)

# Store in graph
for context in contexts:
    graph.add_entity(context)
    graph.add_triple(
        subject_id=context.drug_rxcui,
        predicate="has_india_context",
        object_id=context.context_id
    )
""")
