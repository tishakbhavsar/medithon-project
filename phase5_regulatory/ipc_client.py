"""
IPC Client - Indian Pharmacopoeia Commission
=============================================

PHASE 5: India Regulatory Anchoring

Queries Indian Pharmacopoeia Commission standards for:
- Salt/strength standards
- Pharmaceutical specifications
- Quality control parameters

IPC is India's official body for drug quality standards.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import List, Dict, Optional, Any
from dataclasses import dataclass


@dataclass
class IPCStandard:
    """Indian Pharmacopoeia standard for a drug."""
    drug_name: str  # INN name
    rxcui: Optional[str]
    ipc_monograph: str  # IPC monograph reference
    salt_forms: List[str]  # Approved salt forms
    standard_strengths: List[str]  # Standard strengths
    dosage_forms: List[str]  # Approved dosage forms
    quality_standards: Dict[str, str]  # Quality parameters
    storage_conditions: Optional[str] = None
    shelf_life: Optional[str] = None


class IPCClient:
    """
    Client for Indian Pharmacopoeia Commission standards.
    
    PHASE 5: India Regulatory Anchoring
    
    IPC provides pharmaceutical standards for drugs marketed in India.
    These are quality control specifications, not approvals.
    
    Data source: Indian Pharmacopoeia (IP)
    Website: https://ipc.gov.in/
    """
    
    def __init__(self):
        """Initialize with sample IPC standards."""
        self.ipc_data: Dict[str, IPCStandard] = {}
        self._load_sample_standards()
    
    def _load_sample_standards(self) -> None:
        """
        Load sample IPC standards.
        
        NOTE: Sample data for demonstration.
        In production: Parse Indian Pharmacopoeia monographs.
        """
        
        sample_standards = [
            IPCStandard(
                drug_name="metoprolol",
                rxcui="6918",
                ipc_monograph="IP 2023 Vol II p.1234",
                salt_forms=["metoprolol tartrate", "metoprolol succinate"],
                standard_strengths=["25mg", "50mg", "100mg"],
                dosage_forms=["tablet", "extended-release tablet", "injection"],
                quality_standards={
                    "assay": "98.0% - 102.0%",
                    "related_substances": "Not more than 1.0%",
                    "dissolution": "Not less than 80% in 30 minutes"
                },
                storage_conditions="Store below 25°C, protect from light",
                shelf_life="36 months"
            ),
            IPCStandard(
                drug_name="atenolol",
                rxcui="1202",
                ipc_monograph="IP 2023 Vol I p.567",
                salt_forms=["atenolol"],
                standard_strengths=["25mg", "50mg", "100mg"],
                dosage_forms=["tablet"],
                quality_standards={
                    "assay": "98.0% - 102.0%",
                    "related_substances": "Not more than 0.5%",
                    "dissolution": "Not less than 75% in 45 minutes"
                },
                storage_conditions="Store below 30°C",
                shelf_life="36 months"
            ),
            IPCStandard(
                drug_name="amlodipine",
                rxcui="17767",
                ipc_monograph="IP 2023 Vol I p.234",
                salt_forms=["amlodipine besylate"],
                standard_strengths=["2.5mg", "5mg", "10mg"],
                dosage_forms=["tablet"],
                quality_standards={
                    "assay": "95.0% - 105.0%",
                    "related_substances": "Not more than 1.0%",
                    "dissolution": "Not less than 80% in 30 minutes"
                },
                storage_conditions="Store below 25°C",
                shelf_life="36 months"
            ),
            IPCStandard(
                drug_name="metformin",
                rxcui="6809",
                ipc_monograph="IP 2023 Vol II p.890",
                salt_forms=["metformin hydrochloride"],
                standard_strengths=["500mg", "850mg", "1000mg"],
                dosage_forms=["tablet", "extended-release tablet"],
                quality_standards={
                    "assay": "98.5% - 101.5%",
                    "related_substances": "Not more than 0.5%",
                    "dissolution": "Not less than 80% in 30 minutes (IR), 20%-40% in 1h, 45%-65% in 4h (ER)"
                },
                storage_conditions="Store below 25°C",
                shelf_life="36 months"
            ),
            IPCStandard(
                drug_name="atorvastatin",
                rxcui="83367",
                ipc_monograph="IP 2023 Vol I p.456",
                salt_forms=["atorvastatin calcium"],
                standard_strengths=["10mg", "20mg", "40mg", "80mg"],
                dosage_forms=["tablet"],
                quality_standards={
                    "assay": "95.0% - 105.0%",
                    "related_substances": "Total impurities not more than 2.0%",
                    "dissolution": "Not less than 80% in 30 minutes"
                },
                storage_conditions="Store below 25°C, protect from light and moisture",
                shelf_life="24 months"
            ),
        ]
        
        # Index by INN name
        for standard in sample_standards:
            self.ipc_data[standard.drug_name.lower()] = standard
    
    def get_standard(self, inn_name: str) -> Optional[IPCStandard]:
        """Get IPC standard for a drug."""
        return self.ipc_data.get(inn_name.lower())
    
    def get_approved_salt_forms(self, inn_name: str) -> List[str]:
        """Get approved salt forms for a drug."""
        standard = self.get_standard(inn_name)
        return standard.salt_forms if standard else []
    
    def get_standard_strengths(self, inn_name: str) -> List[str]:
        """Get standard strengths approved in India."""
        standard = self.get_standard(inn_name)
        return standard.standard_strengths if standard else []
    
    def has_ipc_standard(self, inn_name: str) -> bool:
        """Check if drug has IPC standard (is in Indian Pharmacopoeia)."""
        return inn_name.lower() in self.ipc_data
    
    def get_quality_parameters(self, inn_name: str) -> Optional[Dict[str, str]]:
        """Get quality control parameters."""
        standard = self.get_standard(inn_name)
        return standard.quality_standards if standard else None
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get IPC database statistics."""
        total = len(self.ipc_data)
        
        total_salt_forms = sum(len(s.salt_forms) for s in self.ipc_data.values())
        total_strengths = sum(len(s.standard_strengths) for s in self.ipc_data.values())
        
        return {
            "total_drugs": total,
            "total_salt_forms": total_salt_forms,
            "total_strengths": total_strengths,
            "source": "Indian Pharmacopoeia Commission (IPC)"
        }


# Demo usage
if __name__ == "__main__":
    ipc = IPCClient()
    
    print("=" * 80)
    print("IPC Client - Indian Pharmacopoeia Commission")
    print("=" * 80)
    print("\nPharmaceutical quality standards for drugs in India")
    
    stats = ipc.get_statistics()
    print(f"\n📊 Statistics:")
    print(f"  Drugs with IPC standards: {stats['total_drugs']}")
    print(f"  Total salt forms: {stats['total_salt_forms']}")
    print(f"  Total standard strengths: {stats['total_strengths']}")
    
    print("\n" + "=" * 80)
    print("Example: Metoprolol IPC Standard")
    print("=" * 80)
    
    metoprolol = ipc.get_standard("metoprolol")
    if metoprolol:
        print(f"\n  Drug: {metoprolol.drug_name}")
        print(f"  IPC Monograph: {metoprolol.ipc_monograph}")
        
        print(f"\n  Approved salt forms:")
        for salt in metoprolol.salt_forms:
            print(f"    • {salt}")
        
        print(f"\n  Standard strengths:")
        for strength in metoprolol.standard_strengths:
            print(f"    • {strength}")
        
        print(f"\n  Dosage forms:")
        for form in metoprolol.dosage_forms:
            print(f"    • {form}")
        
        print(f"\n  Quality standards:")
        for param, spec in metoprolol.quality_standards.items():
            print(f"    {param}: {spec}")
        
        print(f"\n  Storage: {metoprolol.storage_conditions}")
        print(f"  Shelf life: {metoprolol.shelf_life}")
    
    print("\n" + "=" * 80)
    print("Salt Form Comparison: Metoprolol")
    print("=" * 80)
    print("""
Metoprolol has TWO approved salt forms in India:
1. Metoprolol Tartrate (immediate release)
2. Metoprolol Succinate (extended release)

Both are on NLEM, both have IPC standards.
Different pharmacokinetics, but same RxCUI (6918).
""")
    
    print("\n" + "=" * 80)
    print("Usage with CDSCO Data")
    print("=" * 80)
    print("""
IPC standards complement CDSCO approvals:

CDSCO: Regulatory approval (can this drug be sold?)
IPC: Quality standards (what purity/quality is required?)

Example workflow:
1. Check CDSCO: Is metoprolol approved? ✓ Yes
2. Check IPC: What are the quality standards? → Assay 98-102%, etc.
3. Manufacturers must meet IPC standards to sell in India
""")
    
    print("\n" + "=" * 80)
    print("Data Sources for Production")
    print("=" * 80)
    print("""
To use real IPC data:
1. Indian Pharmacopoeia (IP): Official publication
   - Volume I: A-M drugs
   - Volume II: N-Z drugs
   - Volume III: Formulations

2. IPC Website: https://ipc.gov.in/
   - Digital monographs
   - Updates and addenda

3. IPC API (if available):
   - Query monographs programmatically

NOTE: IP is published every 5 years with annual addenda.
""")
