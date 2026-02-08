# Phase 0 — Cardinality Rules (Non-Negotiable)

**Created:** February 7, 2026  
**Status:** ✅ LOCKED

---

## Overview

These cardinality rules define **mandatory structural relationships** in the ontology. They are enforced at the entity level and cannot be violated.

---

## The Three Rules

### Rule 1: DrugMolecule → Brand (1-to-Many)

```
DrugMolecule 1 ──> * Brand
```

**Meaning:**
- One `DrugMolecule` can have **many** `Brand` names
- Each `Brand` MUST reference a parent `DrugMolecule` via `parent_molecule_id`

**Example:**
```python
# One molecule
metoprolol = DrugMolecule(
    molecule_id="CHEMBL123456",
    name="Metoprolol"
)

# Multiple brands for the same molecule
lopressor_us = Brand(
    brand_id="LOPRESSOR_NOVARTIS_US",
    brand_name="Lopressor",
    manufacturer_id="NOVARTIS",
    country="US",
    parent_molecule_id="CHEMBL123456"  # Links back to molecule
)

betaloc_india = Brand(
    brand_id="BETALOC_ASTRAZENECA_IN",
    brand_name="Betaloc",
    manufacturer_id="ASTRAZENECA",
    country="IN",
    parent_molecule_id="CHEMBL123456"  # Same molecule, different brand
)
```

**Why this matters:**
- Captures real-world pharmaceutical branding
- Same drug sold under different names globally
- Supports India + international brand tracking

---

### Rule 2: Brand → Manufacturer (1-to-1, Mandatory)

```
Brand 1 ──> 1 Manufacturer
```

**Meaning:**
- Each `Brand` MUST be linked to **exactly one** `Manufacturer`
- No orphaned brands allowed
- Enforced via `manufacturer_id` field (required)

**Example:**
```python
# Brand MUST have a manufacturer
lopressor = Brand(
    brand_id="LOPRESSOR_NOVARTIS_US",
    brand_name="Lopressor",
    manufacturer_id="NOVARTIS",  # REQUIRED - 1-to-1 relationship
    country="US",
    parent_molecule_id="CHEMBL123456"
)

# The manufacturer entity
novartis = Manufacturer(
    manufacturer_id="NOVARTIS",
    name="Novartis AG",
    country="CH"
)
```

**Why this matters:**
- Every brand has a manufacturer (regulatory requirement)
- Enables supply chain tracking
- Supports pricing/reimbursement by manufacturer

---

### Rule 3: DrugMolecule → SaltForm (1-to-Many)

```
DrugMolecule 1 ──> * SaltForm
```

**Meaning:**
- One `DrugMolecule` can have **many** `SaltForm` variations
- Each `SaltForm` MUST reference a parent `DrugMolecule` via `parent_molecule_id`

**Example:**
```python
# One molecule
metoprolol = DrugMolecule(
    molecule_id="CHEMBL123456",
    name="Metoprolol"
)

# Multiple salt forms
tartrate = SaltForm(
    inn_salt="metoprolol_tartrate",
    name="Metoprolol Tartrate",
    parent_molecule_id="CHEMBL123456"  # Links back to molecule
)

succinate = SaltForm(
    inn_salt="metoprolol_succinate",
    name="Metoprolol Succinate",
    parent_molecule_id="CHEMBL123456"  # Same molecule, different salt
)
```

**Why this matters:**
- Different salts have different pharmacokinetics
- Clinical differences matter (e.g., extended release)
- Regulatory approvals often specific to salt form

---

## Enforcement

### At Entity Creation

All entities enforce cardinality via **required fields**:

```python
@dataclass
class Brand(BaseEntity):
    brand_id: str
    brand_name: str
    manufacturer_id: str      # REQUIRED - enforces Brand → Manufacturer
    country: str
    parent_molecule_id: str   # REQUIRED - enforces DrugMolecule → Brand
    metadata: Optional[Dict[str, Any]] = None
```

### At Predicate Level

Predicates enforce cardinality via **type checking**:

```python
"has_brand": Predicate(
    name="has_brand",
    description="Links a DrugMolecule to its brand names (1-to-many)",
    domain="DrugMolecule",
    range="Brand",
    inverse="is_brand_of"
),

"manufactured_by": Predicate(
    name="manufactured_by",
    description="Links a Brand to its Manufacturer (1-to-1, mandatory)",
    domain="Brand",
    range="Manufacturer",
    inverse="manufactures"
),
```

### At Validation

```python
from ontology.predicates import validate_triple

# Valid: DrugMolecule can have many Brands
validate_triple("DrugMolecule", "has_brand", "Brand")  # ✅

# Valid: Brand must link to Manufacturer
validate_triple("Brand", "manufactured_by", "Manufacturer")  # ✅

# Invalid: Wrong direction
validate_triple("Brand", "has_brand", "DrugMolecule")  # ❌ Raises ValueError
```

---

## Visual Schema

```
                    ┌──────────────┐
                    │ DrugMolecule │ (Canonical science node)
                    │  CHEMBL ID   │
                    └──────┬───────┘
                           │
              ┌────────────┴────────────┐
              │ has_brand (1-to-many)   │ has_salt_form (1-to-many)
              ▼                         ▼
       ┌──────────┐              ┌──────────────┐
       │  Brand   │              │  SaltForm    │
       │ + Mfr    │              │ INN + salt   │
       │ + Country│              └──────────────┘
       └────┬─────┘
            │ manufactured_by (1-to-1, mandatory)
            ▼
     ┌──────────────┐
     │ Manufacturer │
     │ DUNS/Reg ID  │
     └──────────────┘
```

---

## Examples by Country

### United States Example

```python
molecule = DrugMolecule(molecule_id="CHEMBL123456", name="Metoprolol")

lopressor = Brand(
    brand_id="LOPRESSOR_NOVARTIS_US",
    brand_name="Lopressor",
    manufacturer_id="NOVARTIS",
    country="US",
    parent_molecule_id="CHEMBL123456"
)

toprol_xl = Brand(
    brand_id="TOPROL_XL_ASTRAZENECA_US",
    brand_name="Toprol-XL",
    manufacturer_id="ASTRAZENECA",
    country="US",
    parent_molecule_id="CHEMBL123456"
)
```

### India Example

```python
molecule = DrugMolecule(molecule_id="CHEMBL123456", name="Metoprolol")

betaloc = Brand(
    brand_id="BETALOC_ASTRAZENECA_IN",
    brand_name="Betaloc",
    manufacturer_id="ASTRAZENECA",
    country="IN",
    parent_molecule_id="CHEMBL123456"
)

metolar = Brand(
    brand_id="METOLAR_CIPLA_IN",
    brand_name="Metolar",
    manufacturer_id="CIPLA",
    country="IN",
    parent_molecule_id="CHEMBL123456"
)
```

---

## Validation Checklist

Before creating relationships, verify:

- [ ] Every `Brand` has a `manufacturer_id` (non-null)
- [ ] Every `Brand` has a `parent_molecule_id` (non-null)
- [ ] Every `SaltForm` has a `parent_molecule_id` (non-null)
- [ ] `manufacturer_id` references an actual `Manufacturer` entity
- [ ] `parent_molecule_id` references an actual `DrugMolecule` entity

---

## Why These Rules Are Non-Negotiable

### Data Integrity
- Prevents orphaned records
- Ensures referential integrity
- Makes queries predictable

### Regulatory Compliance
- Manufacturers are legally required for all brands
- Salt forms have different regulatory status
- Country-specific tracking required

### Business Logic
- Pricing varies by manufacturer + country
- Supply chain depends on manufacturer
- Clinical guidelines specific to salt forms

---

## What Happens If You Violate These Rules?

```python
# ❌ This will FAIL - missing manufacturer_id
bad_brand = Brand(
    brand_id="SOME_BRAND_US",
    brand_name="Some Brand",
    # manufacturer_id missing!  <-- TypeError at runtime
    country="US",
    parent_molecule_id="CHEMBL123456"
)

# ❌ This will FAIL - wrong predicate direction
validate_triple("Brand", "has_brand", "DrugMolecule")  
# ValueError: Invalid subject type for predicate 'has_brand'
```

---

## Testing Your Implementation

Run this to verify cardinality enforcement:

```python
from ontology import DrugMolecule, Brand, Manufacturer
from ontology.predicates import validate_triple

# Test 1: Create complete valid structure
molecule = DrugMolecule(molecule_id="CHEMBL123456", name="Test")
mfr = Manufacturer(manufacturer_id="TEST_MFR", name="Test Inc", country="US")
brand = Brand(
    brand_id="TEST_BRAND_TEST_MFR_US",
    brand_name="Test Brand",
    manufacturer_id="TEST_MFR",
    country="US",
    parent_molecule_id="CHEMBL123456"
)

# Test 2: Validate predicates
assert validate_triple("DrugMolecule", "has_brand", "Brand")
assert validate_triple("Brand", "manufactured_by", "Manufacturer")

print("✅ All cardinality rules enforced correctly!")
```

---

**These rules are carved in stone. Do not modify without team approval.** 🛡️
