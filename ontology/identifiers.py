"""
Canonical Identifier Schema
============================

This module defines the canonical identifier system for each entity type.
These mappings are LOCKED for Phase 0 and should not be changed.
"""

from dataclasses import dataclass
from typing import Optional, Dict
import re


@dataclass
class CanonicalID:
    """Represents a canonical identifier with validation rules."""
    
    entity_type: str
    id_system: str
    id_value: str
    id_pattern: Optional[str] = None  # Regex pattern for validation
    
    def validate(self) -> bool:
        """Validate the ID against its pattern if defined."""
        if self.id_pattern:
            pattern = re.compile(self.id_pattern)
            if not pattern.match(self.id_value):
                raise ValueError(
                    f"Invalid {self.id_system} ID for {self.entity_type}: "
                    f"{self.id_value} does not match pattern {self.id_pattern}"
                )
        return True
    
    def __str__(self) -> str:
        return f"{self.id_system}:{self.id_value}"


class IDRegistry:
    """
    Central registry for canonical ID systems.
    
    This is the single source of truth for which ID system
    to use for each entity type.
    """
    
    # Canonical ID mappings (LOCKED for Phase 0)
    CANONICAL_SYSTEMS = {
        "DrugMolecule": {
            "id_system": "ChEMBL/PubChem",
            "id_field": "molecule_id",
            "pattern": r"^(CHEMBL\d+|CID\d+)$",  # ChEMBL or PubChem format
            "description": "ChEMBL ID or PubChem CID",
            "example": "CHEMBL123456"
        },
        "Drug": {
            "id_system": "RxNorm",
            "id_field": "rxcui",
            "pattern": r"^\d+$",  # RxCUI is numeric
            "description": "RxNorm Concept Unique Identifier",
            "example": "198440"
        },
        "ActiveIngredient": {
            "id_system": "WHO INN",
            "id_field": "inn",
            "pattern": r"^[a-z][a-z0-9\-]+$",  # Lowercase alphanumeric with hyphens
            "description": "WHO International Nonproprietary Name",
            "example": "metoprolol"
        },
        "SaltForm": {
            "id_system": "WHO INN + Salt",
            "id_field": "inn_salt",
            "pattern": r"^[a-z][a-z0-9\-]+_[a-z]+$",  # INN_salt format
            "description": "INN with salt designation (links to DrugMolecule)",
            "example": "metoprolol_tartrate"
        },
        "BiologicalTarget": {
            "id_system": "UniProt",
            "id_field": "uniprot_id",
            "pattern": r"^[A-Z][A-Z0-9]{5}$|^[A-Z][0-9][A-Z0-9]{3}[0-9]$",  # UniProt format
            "description": "UniProt Accession Number",
            "example": "P08588"
        },
        "Brand": {
            "id_system": "Brand + Manufacturer + Country",
            "id_field": "brand_id",
            "pattern": r"^[A-Z0-9_]+_[A-Z0-9_]+_[A-Z]{2}$",  # BRAND_MFR_COUNTRY format
            "description": "Generated from brand name + manufacturer ID + country",
            "example": "LOPRESSOR_NOVARTIS_US"
        },
        "Manufacturer": {
            "id_system": "DUNS or Registration ID",
            "id_field": "manufacturer_id",
            "pattern": r"^[A-Z0-9\-]+$",  # Alphanumeric with hyphens
            "description": "DUNS number or national company registration ID",
            "example": "NOVARTIS"
        },
        "Pathway": {
            "id_system": "Multiple (Reactome/KEGG)",
            "id_field": "pathway_id",
            "pattern": r"^(R-[A-Z]{3}-\d+|hsa\d+)$",  # Reactome or KEGG format
            "description": "Pathway database identifier",
            "example": "R-HSA-109582"
        },
        "Condition": {
            "id_system": "ICD-10",
            "id_field": "icd10",
            "pattern": r"^[A-Z]\d{2}(\.\d{1,2})?$",  # ICD-10 format
            "description": "ICD-10 code (primary), SNOMED CT (secondary)",
            "example": "I50.1"
        },
        "ClinicalTrial": {
            "id_system": "NCT",
            "id_field": "nct_id",
            "pattern": r"^NCT\d{8}$",  # NCT identifier format
            "description": "ClinicalTrials.gov identifier",
            "example": "NCT04567890"
        },
        "Guideline": {
            "id_system": "Source + Year Hash",
            "id_field": "guideline_id",
            "pattern": r"^[A-Z_]+_\d{4}_[A-Z_]+$",  # SOURCE_YEAR_TOPIC format
            "description": "Generated from source organization + year + topic",
            "example": "ACC_AHA_2019_HF"
        },
        "RegulatoryApproval": {
            "id_system": "Agency + Drug + Date",
            "id_field": "approval_id",
            "pattern": r"^[A-Z]+_\d+_\d{8}$",  # AGENCY_RXCUI_YYYYMMDD format
            "description": "Generated from agency + drug RxCUI + approval date",
            "example": "FDA_198440_20201215"
        },
        "EvidenceStatement": {
            "id_system": "Content Hash",
            "id_field": "statement_id",
            "pattern": r"^[a-f0-9]{16}$",  # 16-character hex hash
            "description": "SHA-256 hash of (subject, predicate, object, source)",
            "example": "a3f8c9d2e1b4f5a6"
        },
        "MOAFact": {
            "id_system": "Content Hash",
            "id_field": "moa_fact_id",
            "pattern": r"^[a-f0-9]{16}$",  # 16-character hex hash
            "description": "SHA-256 hash of (drug_rxcui, target_id, interaction_type, source_id)",
            "example": "b7e9a2d3c1f5e4a8"
        }
    }
    
    @classmethod
    def get_id_system(cls, entity_type: str) -> Optional[Dict]:
        """Get the canonical ID system for an entity type."""
        return cls.CANONICAL_SYSTEMS.get(entity_type)
    
    @classmethod
    def validate_id(cls, entity_type: str, id_value: str) -> bool:
        """
        Validate an ID value against the canonical pattern for its entity type.
        
        Args:
            entity_type: The type of entity (e.g., "Drug", "ActiveIngredient")
            id_value: The ID value to validate
            
        Returns:
            True if valid, raises ValueError if invalid
        """
        system = cls.get_id_system(entity_type)
        if not system:
            raise ValueError(f"Unknown entity type: {entity_type}")
        
        pattern = system.get("pattern")
        if pattern:
            if not re.match(pattern, id_value):
                raise ValueError(
                    f"Invalid {system['id_system']} ID for {entity_type}: "
                    f"{id_value} does not match expected format. "
                    f"Example: {system['example']}"
                )
        
        return True
    
    @classmethod
    def get_all_systems(cls) -> Dict:
        """Get all canonical ID systems as a dictionary."""
        return cls.CANONICAL_SYSTEMS.copy()
    
    @classmethod
    def print_summary(cls) -> None:
        """Print a summary of all canonical ID systems."""
        print("=" * 80)
        print("CANONICAL IDENTIFIER SYSTEMS (Phase 0)")
        print("=" * 80)
        for entity_type, system in cls.CANONICAL_SYSTEMS.items():
            print(f"\n{entity_type}:")
            print(f"  ID System: {system['id_system']}")
            print(f"  Field: {system['id_field']}")
            print(f"  Description: {system['description']}")
            print(f"  Example: {system['example']}")


# Quick reference lookup table
ID_LOOKUP_TABLE = {
    "DrugMolecule": "ChEMBL/PubChem ID",
    "Drug": "RxNorm RxCUI",
    "ActiveIngredient": "WHO INN",
    "SaltForm": "INN + salt suffix",
    "Brand": "Brand + Manufacturer + Country",
    "Manufacturer": "DUNS or Registration ID",
    "BiologicalTarget": "UniProt ID",
    "Pathway": "Reactome/KEGG ID",
    "Condition": "ICD-10 + SNOMED",
    "ClinicalTrial": "NCT ID",
    "Guideline": "Source + year hash",
    "RegulatoryApproval": "Agency + Drug + Date",
    "EvidenceStatement": "Content hash",
    "MOAFact": "Content hash (Phase 2)"
}


def get_canonical_id_info(entity_type: str) -> str:
    """Quick lookup for canonical ID system."""
    return ID_LOOKUP_TABLE.get(entity_type, "Unknown entity type")
