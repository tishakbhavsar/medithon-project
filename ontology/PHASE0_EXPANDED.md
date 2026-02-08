# Phase 0 — Expanded Ontology Summary ✅

**Date:** February 7, 2026  
**Version:** 2.0 (Expanded with Brand/Manufacturer)  
**Status:** LOCKED and PRODUCTION READY

---

## What Changed

### Added Entities (3 new)
1. **DrugMolecule** — Canonical science node (ChEMBL/PubChem ID)
2. **Brand** — Brand names (India + global) with manufacturer + country
3. **Manufacturer** — Pharmaceutical manufacturers (DUNS/Registration ID)

### Added Predicates (2 new)
1. **has_brand** — DrugMolecule → Brand (1-to-many)
2. **manufactured_by** — Brand → Manufacturer (1-to-1, mandatory)

### Updated Predicates (1 changed)
- **has_salt_form** — Now DrugMolecule → SaltForm (was ActiveIngredient → SaltForm)

---

## Current State

### Entity Count: 13 Total

| Category | Entities |
|----------|----------|
| **Drug Hierarchy** | DrugMolecule, Drug, ActiveIngredient, SaltForm, Brand, Manufacturer |
| **Biological** | BiologicalTarget, Pathway |
| **Clinical** | Condition, ClinicalTrial, Guideline |
| **Regulatory** | RegulatoryApproval |
| **Evidence** | EvidenceStatement |

### Predicate Count: 10 Total

| # | Predicate | Type |
|---|-----------|------|
| 1-4 | has_active_ingredient, has_salt_form, has_brand, manufactured_by | **Structural** |
| 5-6 | targets, modulates_pathway | **Mechanistic** |
| 7-8 | approved_for, contraindicated_in | **Regulatory** |
| 9-10 | studied_in, guideline_recommended_for | **Evidence** |

---

## Non-Negotiable Cardinality Rules

```
┌──────────────┐
│ DrugMolecule │ ◄── Canonical science node (highest level)
└──────┬───────┘
       │
       ├─► has_brand (1-to-many) ──► Brand ──► manufactured_by (1-to-1) ──► Manufacturer
       │
       └─► has_salt_form (1-to-many) ──► SaltForm
```

**Enforcement:**
- Every `Brand` MUST have exactly one `Manufacturer`
- Every `Brand` MUST link to a `DrugMolecule`
- Every `SaltForm` MUST link to a `DrugMolecule`

See [`CARDINALITY_RULES.md`](CARDINALITY_RULES.md) for complete documentation.

---

## File Structure

```
ontology/
├── __init__.py                  # Module exports (13 entities, 10 predicates)
├── entities.py                  # All 13 canonical entity types
├── identifiers.py               # Canonical ID systems with validation
├── predicates.py                # 10 allowed predicates with cardinality
├── demo_ontology.py             # Demo script (run to test)
├── README.md                    # Full API documentation
└── CARDINALITY_RULES.md         # Detailed cardinality documentation
```

---

## Quick Reference

### Import All Entities

```python
from ontology import (
    DrugMolecule, Drug, ActiveIngredient, SaltForm,
    Brand, Manufacturer, BiologicalTarget, Pathway,
    Condition, ClinicalTrial, Guideline,
    RegulatoryApproval, EvidenceStatement
)
```

### Create Brand with Cardinality

```python
from ontology import DrugMolecule, Brand, Manufacturer

# 1. Create molecule (top level)
molecule = DrugMolecule(
    molecule_id="CHEMBL123456",
    name="Metoprolol"
)

# 2. Create manufacturer
novartis = Manufacturer(
    manufacturer_id="NOVARTIS",
    name="Novartis AG",
    country="CH"
)

# 3. Create brand (enforces 1-to-1 with manufacturer)
lopressor = Brand(
    brand_id=Brand.generate_id("Lopressor", "NOVARTIS", "US"),
    brand_name="Lopressor",
    manufacturer_id="NOVARTIS",  # REQUIRED
    country="US",
    parent_molecule_id="CHEMBL123456"  # REQUIRED
)
```

### Validate Relationships

```python
from ontology import IDRegistry
from ontology.predicates import validate_triple, validate_predicate

# Validate IDs
IDRegistry.validate_id("DrugMolecule", "CHEMBL123456")  # ✅
IDRegistry.validate_id("Brand", "LOPRESSOR_NOVARTIS_US")  # ✅

# Validate predicates
validate_predicate("has_brand")  # ✅
validate_predicate("manufactured_by")  # ✅

# Validate complete triples (type safety)
validate_triple("DrugMolecule", "has_brand", "Brand")  # ✅
validate_triple("Brand", "manufactured_by", "Manufacturer")  # ✅
```

---

## Country-Specific Examples

### India Brands

```python
# Cipla brand in India
metolar_in = Brand(
    brand_id="METOLAR_CIPLA_IN",
    brand_name="Metolar",
    manufacturer_id="CIPLA",
    country="IN",
    parent_molecule_id="CHEMBL123456"
)

# Sun Pharma brand in India
metxl_in = Brand(
    brand_id="METXL_SUNPHARMA_IN",
    brand_name="Met XL",
    manufacturer_id="SUNPHARMA",
    country="IN",
    parent_molecule_id="CHEMBL123456"
)
```

### Global Brands (Same Molecule)

```python
# US brands
lopressor_us = Brand(brand_id="LOPRESSOR_NOVARTIS_US", ...)
toprol_us = Brand(brand_id="TOPROL_XL_ASTRAZENECA_US", ...)

# UK brands
betaloc_uk = Brand(brand_id="BETALOC_ASTRAZENECA_UK", ...)

# India brands
metolar_in = Brand(brand_id="METOLAR_CIPLA_IN", ...)
```

All share `parent_molecule_id="CHEMBL123456"`

---

## Testing

### Run the Demo

```powershell
cd C:\Users\chris\Desktop\CodeSpace\MediThon26
python ontology/demo_ontology.py
```

Expected output:
- ✅ All entity validations pass
- ✅ All ID validations pass
- ✅ All predicate validations pass
- ✅ All triple validations pass
- ✅ Cardinality rules enforced

### Manual Test

```python
from ontology import DrugMolecule, Brand, Manufacturer, IDRegistry

# Test DrugMolecule
m = DrugMolecule(molecule_id="CHEMBL123456", name="Test")
assert m.validate()
assert IDRegistry.validate_id("DrugMolecule", "CHEMBL123456")

# Test Brand with cardinality
b = Brand(
    brand_id="TEST_MFR_US",
    brand_name="Test",
    manufacturer_id="MFR",  # Required by cardinality
    country="US",
    parent_molecule_id="CHEMBL123456"  # Required by cardinality
)
assert b.validate()

print("✅ All tests passed!")
```

---

## Migration Guide

If you have existing code using the old ontology:

### Before (v1.0)

```python
from ontology import ActiveIngredient, SaltForm

ingredient = ActiveIngredient(inn="metoprolol", name="Metoprolol")
salt = SaltForm(
    inn_salt="metoprolol_tartrate",
    name="Metoprolol Tartrate",
    parent_inn="metoprolol"  # OLD: referenced ActiveIngredient
)
```

### After (v2.0)

```python
from ontology import DrugMolecule, ActiveIngredient, SaltForm

# Now use DrugMolecule as the top-level entity
molecule = DrugMolecule(molecule_id="CHEMBL123456", name="Metoprolol")
ingredient = ActiveIngredient(inn="metoprolol", name="Metoprolol")
salt = SaltForm(
    inn_salt="metoprolol_tartrate",
    name="Metoprolol Tartrate",
    parent_molecule_id="CHEMBL123456"  # NEW: references DrugMolecule
)
```

---

## Documentation

- **Full API Reference:** [`ontology/README.md`](ontology/README.md)
- **Cardinality Rules:** [`ontology/CARDINALITY_RULES.md`](ontology/CARDINALITY_RULES.md)
- **Phase 0 Overview:** [`PHASE0_COMPLETE.md`](PHASE0_COMPLETE.md)
- **Demo Script:** [`ontology/demo_ontology.py`](ontology/demo_ontology.py)

---

## Next Steps

1. ✅ **Phase 0 Complete** — Expanded ontology locked
2. ⏭️ **Integrate with existing pipelines** — Update drug_extraction/ and Clinical_data/
3. ⏭️ **Build brand data sources** — Add India brand databases
4. ⏭️ **Implement manufacturer registry** — DUNS lookup
5. ⏭️ **Add country-specific rules** — India vs US vs EU

---

## Important Notes

### What's Still NOT Included

As per Phase 0 principles:
- ❌ UI components
- ❌ Admin fields (J-codes, NDCs, pricing)
- ❌ Embeddings
- ❌ Confidence scores
- ❌ Authentication
- ❌ API endpoints

### What's Locked

- ✅ 13 entity types (do not add more)
- ✅ 13 canonical ID systems (do not change)
- ✅ 10 predicates (do not add more)
- ✅ 3 cardinality rules (non-negotiable)

---

**Phase 0 v2.0 Complete. Foundation expanded. Brand hierarchy stable. Build with confidence.** 🛡️
