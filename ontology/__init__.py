"""
PHASE 0 — Foundational Ontology Layer
======================================

This module defines the canonical entity types, identifiers, and predicates
that form the basis of the clinical knowledge graph.

⚠️  WARNING: Changes to this ontology should be rare and carefully considered.
   All downstream data depends on these definitions.
"""

from .entities import (
    DrugMolecule,
    Drug,
    ActiveIngredient,
    SaltForm,
    Brand,
    Manufacturer,
    BiologicalTarget,
    Pathway,
    Condition,
    ClinicalTrial,
    Guideline,
    RegulatoryApproval,
    EvidenceStatement,
    MOAFact,  # Phase 2
)

from .identifiers import CanonicalID, IDRegistry

from .predicates import Predicate, ALLOWED_PREDICATES

__all__ = [
    # Entities
    "DrugMolecule",
    "Drug",
    "ActiveIngredient",
    "SaltForm",
    "Brand",
    "Manufacturer",
    "BiologicalTarget",
    "Pathway",
    "Condition",
    "ClinicalTrial",
    "Guideline",
    "RegulatoryApproval",
    "EvidenceStatement",
    "MOAFact",  # Phase 2
    # Identifiers
    "CanonicalID",
    "IDRegistry",
    # Predicates
    "Predicate",
    "ALLOWED_PREDICATES",
]
