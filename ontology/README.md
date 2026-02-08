# PHASE 0 — Foundational Ontology

**Status:** ✅ LOCKED for Phase 0  
**Last Updated:** February 7, 2026  
**Team Decision Required:** Any changes to this ontology

---

## ⚠️ Critical Warning

This ontology is the foundation for the entire clinical knowledge graph. All downstream data, admin layers, and features depend on these definitions being stable.

**DO NOT:**
- Add new entity types without team consensus
- Change canonical ID systems
- Add predicates to the whitelist
- Implement UI components yet
- Add admin/pricing fields
- Add embeddings or confidence scores

---

## Overview

Phase 0 establishes three immutable foundations:

1. **13 Canonical Entity Types** — The complete data model
2. **Canonical Identifier Systems** — One ID system per entity type
3. **10 Allowed Predicates** — The only relationships permitted
4. **Cardinality Rules** — Non-negotiable relationship constraints

---

## 1. Canonical Entity Types

### Complete Entity List

| Entity | Description | Defined In |
|--------|-------------|------------|
| **DrugMolecule** | Canonical science node (highest level) | [entities.py](entities.py) |
| **Drug** | Drug product | [entities.py](entities.py) |
| **ActiveIngredient** | Pharmaceutical ingredient (INN) | [entities.py](entities.py) |
| **SaltForm** | Salt/ester form of molecule | [entities.py](entities.py) |
| **Brand** | Brand name (India + global) | [entities.py](entities.py) |
| **Manufacturer** | Pharmaceutical manufacturer | [entities.py](entities.py) |
| **BiologicalTarget** | Protein, receptor, enzyme | [entities.py](entities.py) |
| **Pathway** | Biological pathway | [entities.py](entities.py) |
| **Condition** | Medical condition/disease | [entities.py](entities.py) |
| **ClinicalTrial** | Clinical trial | [entities.py](entities.py) |
| **Guideline** | Clinical guideline | [entities.py](entities.py) |
| **RegulatoryApproval** | Approval event | [entities.py](entities.py) |
| **EvidenceStatement** | Statement of clinical evidence | [entities.py](entities.py) |

All entity types inherit from `BaseEntity` and implement:
- `get_canonical_id()` — Returns the canonical identifier
- `get_entity_type()` — Returns the entity type name
- `validate()` — Validates required fields

### Non-Negotiable Cardinality Rules

These structural relationships are **mandatory** and **enforced**:

```
DrugMolecule 1 ──> * Brand
Brand 1 ──> 1 Manufacturer  
DrugMolecule 1 ──> * SaltForm
```

**What this means:**
- One `DrugMolecule` can have many `Brand` names (e.g., Lopressor, Betaloc)
- Each `Brand` MUST be linked to exactly one `Manufacturer`
- One `DrugMolecule` can have many `SaltForm` variations (e.g., tartrate, succinate)

**Why this matters:**
- Enforces data integrity at the schema level
- Prevents orphaned brands without manufacturers
- Captures real-world pharmaceutical relationships
- Supports India + global brand tracking

---

## 2. Canonical Identifier Systems

**Principle:** One ID system per entity type. Never change.

| Entity Type | Canonical ID | Example | Pattern |
|-------------|-------------|---------|---------|  
| **DrugMolecule** | ChEMBL/PubChem ID | `CHEMBL123456` | ChEMBL or PubChem |
| **Drug** | RxNorm RxCUI | `198440` | Numeric |
| **ActiveIngredient** | WHO INN | `metoprolol` | Lowercase alphanumeric |
| **SaltForm** | INN + salt suffix | `metoprolol_tartrate` | `{inn}_{salt}` |
| **Brand** | Brand + Mfr + Country | `LOPRESSOR_NOVARTIS_US` | `{brand}_{mfr}_{country}` |
| **Manufacturer** | DUNS or Reg ID | `NOVARTIS` | Alphanumeric |
| **BiologicalTarget** | UniProt ID | `P08588` | UniProt accession |
| **Pathway** | Reactome/KEGG ID | `R-HSA-109582` | Database-specific |
| **Condition** | ICD-10 + SNOMED | `I50.1` (+ SNOMED) | ICD-10 code |
| **ClinicalTrial** | NCT ID | `NCT04567890` | `NCT` + 8 digits |
| **Guideline** | Source + year hash | `ACC_AHA_2019_HF` | `{source}_{year}_{topic}` |
| **RegulatoryApproval** | Agency + drug + date | `FDA_198440_20201215` | `{agency}_{rxcui}_{date}` |
| **EvidenceStatement** | Content hash | `a3f8c9d2e1b4f5a6` | SHA-256 (16 chars) |

**See:** [identifiers.py](identifiers.py) for validation logic and patterns.

---

## 3. Predicate Whitelist

**Only 10 predicates are allowed.** Any attempt to use others will be rejected.

| # | Predicate | Domain → Range | Description |
|---|-----------|----------------|-------------|
| 1 | `has_active_ingredient` | Drug → ActiveIngredient | Drug contains ingredient |
| 2 | `has_salt_form` | DrugMolecule → SaltForm | Molecule has salt form (1-to-many) |
| 3 | `has_brand` | DrugMolecule → Brand | Molecule has brand name (1-to-many) |
| 4 | `manufactured_by` | Brand → Manufacturer | Brand made by manufacturer (1-to-1) |
| 5 | `targets` | Drug\|ActiveIngredient → BiologicalTarget | Targets protein/receptor |
| 6 | `modulates_pathway` | Drug\|ActiveIngredient → Pathway | Affects biological pathway |
| 7 | `approved_for` | Drug → Condition | Approved to treat condition |
| 8 | `contraindicated_in` | Drug → Condition | Should not use for condition |
| 9 | `studied_in` | Drug → ClinicalTrial | Investigated in trial |
| 10 | `guideline_recommended_for` | Drug → Guideline | Recommended by guideline |

**See:** [predicates.py](predicates.py) for validation and usage examples.

---

## Usage Examples

### Creating Entities

```python
from ontology import Drug, ActiveIngredient, Condition, DrugMolecule, Brand, Manufacturer

# Create a drug molecule (highest level)
metoprolol_molecule = DrugMolecule(
    molecule_id="CHEMBL123456",
    name="Metoprolol"
)

# Create brands for this molecule
lopressor = Brand(
    brand_id=Brand.generate_id("Lopressor", "NOVARTIS", "US"),
    brand_name="Lopressor",
    manufacturer_id="NOVARTIS",
    country="US",
    parent_molecule_id="CHEMBL123456"
)

betaloc = Brand(
    brand_id=Brand.generate_id("Betaloc", "ASTRAZENECA", "IN"),
    brand_name="Betaloc",
    manufacturer_id="ASTRAZENECA",
    country="IN",
    parent_molecule_id="CHEMBL123456"
)

# Create manufacturer
novartis = Manufacturer(
    manufacturer_id="NOVARTIS",
    name="Novartis AG",
    country="CH"
)

# Create a drug
metoprolol_drug = Drug(
    rxcui="198440",
    name="Metoprolol Tartrate 50 MG Oral Tablet"
)

# Create an active ingredient
metoprolol_ingredient = ActiveIngredient(
    inn="metoprolol",
    name="Metoprolol"
)

# Create a condition
heart_failure = Condition(
    icd10="I50.1",
    snomed="84114007",
    name="Left ventricular failure"
)
```

### Validating IDs

```python
from ontology import IDRegistry

# Validate a drug ID
IDRegistry.validate_id("Drug", "198440")  # ✅ Valid

# Validate an NCT ID
IDRegistry.validate_id("ClinicalTrial", "NCT04567890")  # ✅ Valid

# Invalid format raises ValueError
IDRegistry.validate_id("Drug", "ABC123")  # ❌ Raises ValueError
```

### Validating Predicates

```python
from ontology.predicates import validate_triple, validate_predicate

# Check if predicate exists
validate_predicate("approved_for")  # ✅ Valid

# Validate a complete triple
validate_triple(
    subject_type="Drug",
    predicate_name="approved_for",
    object_type="Condition"
)  # ✅ Valid

# Invalid predicate
validate_predicate("causes")  # ❌ Raises ValueError
```

### Creating Evidence Statements

```python
from ontology import EvidenceStatement

# Generate a unique statement ID
statement_id = EvidenceStatement.generate_id(
    subject_id="198440",  # Drug RxCUI
    predicate="approved_for",
    object_id="I50.1",  # Condition ICD-10
    source="FDA"
)

# Create the statement
evidence = EvidenceStatement(
    statement_id=statement_id,
    subject_id="198440",
    predicate="approved_for",
    object_id="I50.1",
    source="FDA",
    evidence_level="high"
)
```

---

## API Reference

### Quick Imports

```python
# Import all entity types
from ontology import (
    DrugMolecule, Drug, ActiveIngredient, SaltForm,
    Brand, Manufacturer, BiologicalTarget,
    Pathway, Condition, ClinicalTrial, Guideline,
    RegulatoryApproval, EvidenceStatement
)

# Import identifier utilities
from ontology import CanonicalID, IDRegistry

# Import predicate utilities
from ontology import Predicate, ALLOWED_PREDICATES
from ontology.predicates import validate_predicate, validate_triple
```

### Validation Functions

```python
# Validate entity IDs
IDRegistry.validate_id(entity_type: str, id_value: str) -> bool

# Validate predicates
validate_predicate(predicate_name: str) -> bool
validate_triple(subject_type: str, predicate: str, object_type: str) -> bool

# Get allowed predicates for an entity type
get_allowed_predicates_for_domain(domain: str) -> List[str]
```

### ID Generation Functions

```python
# Generate guideline ID
Guideline.generate_id(source: str, year: int, topic: str) -> str

# Generate regulatory approval ID
RegulatoryApproval.generate_id(agency: str, drug_rxcui: str, date: str) -> str

# Generate evidence statement ID
EvidenceStatement.generate_id(subject: str, pred: str, obj: str, src: str) -> str
```

---

## Testing Your Integration

```python
# Example: Test that your code respects the ontology
from ontology import Drug, IDRegistry
from ontology.predicates import validate_predicate

# 1. Create entity with valid ID
drug = Drug(rxcui="198440", name="Metoprolol")
drug.validate()  # Should pass

# 2. Validate ID format
IDRegistry.validate_id("Drug", "198440")  # Should pass

# 3. Check predicate is allowed
validate_predicate("approved_for")  # Should pass

# 4. Validate triple type safety
validate_triple("Drug", "approved_for", "Condition")  # Should pass
```

---

## Why Phase 0 Matters

### Before Phase 0 (Chaos)
```
- Drug identified by: name? NDC? RxNorm? maybe brand name?
- Conditions: ICD-9? ICD-10? SNOMED? Free text?
- Relationships: "treats", "used_for", "indicated_for" (all mean same thing)
- Result: 6 months of cleanup work
```

### After Phase 0 (Order)
```
✅ Drug = RxNorm RxCUI (always)
✅ Condition = ICD-10 + SNOMED (always)
✅ "Drug treats Condition" = approved_for (always)
✅ Admin layers attach cleanly
```

---

## What's NOT in Phase 0

These are explicitly deferred:

- ❌ **UI Components** — No frontend code yet
- ❌ **Admin Fields** — No J-codes, NDCs, payer rules
- ❌ **Embeddings** — No vector representations
- ❌ **Confidence Scores** — No probabilistic weights
- ❌ **User Authentication** — No auth system
- ❌ **API Endpoints** — No REST/GraphQL APIs yet

These will be added in later phases **after** the ontology is proven stable.

---

## Next Steps

1. ✅ **Phase 0 Complete** — Ontology locked
2. ⏭️ **Phase 1** — Data ingestion using this ontology
3. ⏭️ **Phase 2** — Add admin layers (J-codes, NDCs, payers)
4. ⏭️ **Phase 3** — Build query interfaces
5. ⏭️ **Phase 4** — UI and visualization

---

## Questions?

Before modifying this ontology, ask:

1. Can this be represented with existing entities/predicates?
2. Have we tried all alternatives?
3. Does the entire team agree this change is necessary?
4. Will this break existing data?

If unsure, **don't change it**. Document the use case and discuss with the team first.

---

## File Structure

```
ontology/
├── __init__.py           # Module exports
├── entities.py           # 10 canonical entity types
├── identifiers.py        # Canonical ID systems
├── predicates.py         # 8 allowed predicates
└── README.md            # This file
```

---

**Remember:** This ontology prevents 6 months of regret. Guard it carefully. 🛡️
