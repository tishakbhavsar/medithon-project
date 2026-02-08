"""
Phase 1 — WHO INN Validator
============================

Validator for WHO International Nonproprietary Names (INN).
This is your TIE-BREAKER when brand names are misleading.

WHO INN Lists: https://www.who.int/teams/health-product-and-policy-standards/inn
"""

import re
from typing import Optional, Set, Dict
from dataclasses import dataclass


@dataclass
class INNInfo:
    """Information about an INN name."""
    inn: str
    stem: Optional[str] = None  # e.g., "-mab", "-nib", "-pril"
    classification: Optional[str] = None  # e.g., "monoclonal antibody", "kinase inhibitor"


class INNValidator:
    """
    Validator for WHO INN names.
    
    Phase 1: Basic validation + stem classification.
    Later phases can add full WHO INN database integration.
    """
    
    # Common INN stems and their classifications
    INN_STEMS = {
        # Antibodies
        "-mab": "monoclonal antibody",
        "-mib": "monoclonal antibody fragment",
        
        # Kinase inhibitors
        "-nib": "kinase inhibitor",
        "-tinib": "tyrosine kinase inhibitor",
        
        # Cardiovascular
        "-pril": "ACE inhibitor",
        "-sartan": "angiotensin II receptor antagonist",
        "-olol": "beta-blocker",
        "-dipine": "calcium channel blocker (dihydropyridine)",
        
        # Anti-inflammatory
        "-coxib": "COX-2 inhibitor",
        
        # Antibiotics
        "-cillin": "penicillin antibiotic",
        "-mycin": "macrolide antibiotic",
        "-floxacin": "fluoroquinolone antibiotic",
        
        # Antivirals
        "-vir": "antiviral",
        "-ciclovir": "antiviral (acyclovir-like)",
        
        # Others
        "-azole": "antifungal",
        "-statin": "HMG-CoA reductase inhibitor",
        "-triptan": "5-HT receptor agonist (migraine)",
    }
    
    # Common INN names (Phase 1 - limited set, expand later)
    KNOWN_INNS = {
        # Common cardiovascular
        "metoprolol", "atenolol", "propranolol", "carvedilol", "bisoprolol",
        "amlodipine", "nifedipine", "diltiazem", "verapamil",
        "lisinopril", "enalapril", "ramipril", "perindopril",
        "losartan", "valsartan", "telmisartan", "irbesartan",
        
        # Common analgesics/NSAIDs
        "paracetamol", "acetaminophen", "ibuprofen", "diclofenac",
        "naproxen", "aspirin", "celecoxib",
        
        # Common antibiotics
        "amoxicillin", "azithromycin", "ciprofloxacin", "levofloxacin",
        "cephalexin", "cefixime", "doxycycline", "metronidazole",
        
        # Common diabetes drugs
        "metformin", "glipizide", "gliclazide", "pioglitazone",
        "sitagliptin", "vildagliptin", "insulin",
        
        # Common GI drugs
        "omeprazole", "pantoprazole", "esomeprazole", "ranitidine",
        
        # Common psychiatric
        "sertraline", "fluoxetine", "escitalopram", "alprazolam",
        "clonazepam", "diazepam",
        
        # Add more as needed
    }
    
    def __init__(self):
        """Initialize INN validator."""
        self.known_inns = self.KNOWN_INNS.copy()
    
    def validate(self, name: str) -> bool:
        """
        Validate if a name appears to be a valid INN.
        
        Args:
            name: Name to validate (should be lowercase)
            
        Returns:
            True if likely a valid INN
        """
        name_lower = name.lower().strip()
        
        # Check against known INNs
        if name_lower in self.known_inns:
            return True
        
        # Check for known INN stems
        for stem in self.INN_STEMS.keys():
            if name_lower.endswith(stem):
                return True
        
        # Check if it matches typical INN pattern
        # INNs are typically lowercase, alphanumeric, may have hyphens
        if re.match(r'^[a-z][a-z0-9\-]*[a-z0-9]$', name_lower):
            # Additional heuristic: INNs are usually 5-25 characters
            if 5 <= len(name_lower) <= 25:
                return True
        
        return False
    
    def get_stem(self, inn: str) -> Optional[str]:
        """
        Extract the INN stem from a name.
        
        Args:
            inn: INN name
            
        Returns:
            Stem if found (e.g., "-mab", "-pril")
        """
        inn_lower = inn.lower()
        
        for stem in self.INN_STEMS.keys():
            if inn_lower.endswith(stem):
                return stem
        
        return None
    
    def get_classification(self, inn: str) -> Optional[str]:
        """
        Get the drug classification based on INN stem.
        
        Args:
            inn: INN name
            
        Returns:
            Classification if stem is recognized
        """
        stem = self.get_stem(inn)
        if stem:
            return self.INN_STEMS.get(stem)
        
        return None
    
    def get_info(self, inn: str) -> INNInfo:
        """
        Get comprehensive INN information.
        
        Args:
            inn: INN name
            
        Returns:
            INNInfo object
        """
        stem = self.get_stem(inn)
        classification = self.get_classification(inn)
        
        return INNInfo(
            inn=inn,
            stem=stem,
            classification=classification
        )
    
    def add_known_inn(self, inn: str) -> None:
        """
        Add a new INN to the known list.
        
        Args:
            inn: INN to add (will be lowercased)
        """
        self.known_inns.add(inn.lower())
    
    def is_known_inn(self, inn: str) -> bool:
        """
        Check if an INN is in the known list.
        
        Args:
            inn: INN to check
            
        Returns:
            True if in known list
        """
        return inn.lower() in self.known_inns
    
    def normalize(self, name: str) -> str:
        """
        Normalize a drug name to INN-like format.
        
        Args:
            name: Name to normalize
            
        Returns:
            Normalized name (lowercase, cleaned)
        """
        # Convert to lowercase
        normalized = name.lower().strip()
        
        # Remove common brand suffixes
        suffixes_to_remove = [
            " tablet", " tablets", " capsule", " capsules",
            " injection", " syrup", " suspension", " solution",
            " mg", " mcg", " g", " ml"
        ]
        
        for suffix in suffixes_to_remove:
            if normalized.endswith(suffix):
                normalized = normalized[:-len(suffix)].strip()
        
        # Remove numbers (dosages)
        normalized = re.sub(r'\d+', '', normalized).strip()
        
        # Remove extra spaces and special characters
        normalized = re.sub(r'[^a-z\-]', '', normalized)
        
        return normalized


# Global validator instance
_inn_validator = None

def get_inn_validator() -> INNValidator:
    """Get singleton INN validator instance."""
    global _inn_validator
    if _inn_validator is None:
        _inn_validator = INNValidator()
    return _inn_validator
