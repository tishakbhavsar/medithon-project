# Phase 1 Resolution Module

**Identity & Brand Normalization for Clinical Knowledge Graphs**

---

## What This Module Does

Resolves **brand names → canonical drug molecules** with confidence scoring.

```python
Input:  "Calpol 500 Tablet"
Output: DrugMolecule(rxcui="161", inn="paracetamol") + confidence=0.8
```

---

## Why Phase 1 Matters

> **If identity is wrong, everything downstream breaks.**

- MOA (Mechanism of Action) needs correct molecule
- Clinical trials need correct ingredient
- Guidelines need correct INN
- Pricing needs correct brand → manufacturer → molecule chain

Phase 1 gets identity **right** before adding any clinical data.

---

## Key Features

✅ **RxNorm Integration** — Canonical RxCUI for every molecule  
✅ **WHO INN Validation** — Ingredient name verification  
✅ **India Brand Support** — Market reality (Calpol, Dolo, Telma, etc.)  
✅ **FDC Support** — Fixed-Dose Combinations (Telma-AM = Telmisartan + Amlodipine)  
✅ **Confidence Scoring** — Every mapping has metadata (0.0-1.0)  
✅ **Salt Form Handling** — Tartrate vs Succinate disambiguation  

---

## Installation

```bash
cd phase1_resolution
pip install -r requirements.txt
```

---

## Quick Start

```python
from phase1_resolution import get_resolver

# Create resolver
resolver = get_resolver()

# Resolve a brand
result = resolver.resolve("Calpol 500 Tablet")

# Check success
if result.is_valid():
    print(f"Molecule: {result.molecule.inn_name}")
    print(f"RxCUI: {result.molecule.rxcui}")
    print(f"Confidence: {result.confidence_score:.2f}")
    
    # Check for FDC
    if result.is_fdc():
        print(f"FDC with {len(result.salt_forms)} ingredients")
```

---

## The 5-Step Algorithm

```
1. Parse     → Extract brand_name, strength, formulation
2. Lookup    → Query India brand database
3. Validate  → Check INN against WHO lists
4. Resolve   → Get RxCUI from RxNorm API
5. Graph     → Create entities + relationships
```

See [`brand_resolver.py`](brand_resolver.py) for implementation.

---

## Entities Created

### DrugMolecule (Molecule Truth)
```python
DrugMolecule(
    rxcui="161",           # RxNorm canonical ID
    inn_name="paracetamol" # WHO INN
)
```

### SaltForm (India-Critical)
```python
SaltForm(
    salt_name="metoprolol_tartrate",
    name="Metoprolol Tartrate",
    molecular_variant_of="27306"  # RxCUI of parent
)
```

### Brand (Market Reality)
```python
Brand(
    brand_id="CALPOL_GSK_IN",
    brand_name="Calpol",
    manufacturer_id="GSK",
    marketed_country="IN",
    formulation="tablet",
    strength="500mg",
    is_fdc=False,
    # Confidence metadata
    source_count=1,
    inn_verified=True,
    rxnorm_verified=True
)
```

### Manufacturer
```python
Manufacturer(
    manufacturer_id="GSK",
    name="GSK Pharmaceuticals",
    country="IN"
)
```

---

## Graph Edges (Only These)

```
Brand ───contains──→ SaltForm
SaltForm ───variant_of──→ DrugMolecule
Brand ───manufactured_by──→ Manufacturer
```

**Forbidden in Phase 1:**
```
❌ Brand → treats
❌ Brand → has_MOA
❌ DrugMolecule → targets
```

---

## FDC (Fixed-Dose Combination) Support

### Why FDC Matters

India has many combination drugs (e.g., Telma-AM = Telmisartan 40mg + Amlodipine 5mg).

**Wrong approach:** Create fake "Telmisartan-Amlodipine" molecule ❌

**Right approach:** Link brand to multiple SaltForms ✅

### Example

```python
result = resolver.resolve("Telma-AM 40/5 Tablet")

# Brand is marked as FDC
assert result.brand.is_fdc == True

# Multiple salt forms
assert len(result.salt_forms) == 2
print(result.salt_forms[0].name)  # "Telmisartan"
print(result.salt_forms[1].name)  # "Amlodipine"
```

---

## Confidence Scoring

### Formula
```
Score = RxNorm(0.4) + INN(0.3) + Sources(0.3)
```

### Interpretation
- **≥ 0.7** — High confidence, use directly
- **0.4-0.7** — Medium confidence, may need review
- **< 0.4** — Low confidence, manual verification required

### Example
```python
result = resolver.resolve("Calpol 500 Tablet")
print(result.confidence_score)  # 0.8

# Breakdown
print(result.rxnorm_verified)   # True → +0.4
print(result.inn_verified)      # True → +0.3
print(result.source_count)      # 1    → +0.1
```

---

## RxNorm Client

Direct access to RxNorm API:

```python
from phase1_resolution import get_rxnorm_client

rxnorm = get_rxnorm_client()

# Get RxCUI
result = rxnorm.get_rxcui("paracetamol")
print(result.rxcui)  # "161"

# Get ingredient from brand
result = rxnorm.get_ingredient_from_brand("Tylenol")
print(result.name)   # "acetaminophen"

# Verify ingredient
is_valid = rxnorm.verify_ingredient("metoprolol")
print(is_valid)      # True
```

---

## INN Validator

WHO INN validation and classification:

```python
from phase1_resolution import get_inn_validator

inn = get_inn_validator()

# Validate INN
is_valid = inn.validate("metoprolol")
print(is_valid)  # True

# Get stem classification
info = inn.get_info("rituximab")
print(info.stem)            # "-mab"
print(info.classification)  # "monoclonal antibody"

# Normalize name
clean = inn.normalize("Paracetamol 500mg Tablet")
print(clean)  # "paracetamol"
```

---

## Demo

Run the comprehensive demo:

```bash
python demo_phase1.py
```

### Demo Coverage

1. Single ingredient brands (Calpol, Dolo, Metolar)
2. FDC support (Telma-AM)
3. Exit criteria verification (all pass ✅)
4. Confidence scoring breakdown
5. Phase 1 boundaries (what's forbidden)

Expected output:
```
✅ RESOLUTION SUCCESSFUL
Confidence Score: 0.80
  - RxNorm Verified: ✓
  - INN Verified: ✓
  - Source Count: 1

[DrugMolecule]
  RxCUI: 161
  INN: paracetamol

[SaltForm]
  - Paracetamol (variant_of: 161)

[Brand]
  Brand ID: CALPOL_GSK_IN
  Name: Calpol
  ...
```

---

## India Brand Database

### Phase 1: Hardcoded (6 examples)

| Brand | Ingredient | Manufacturer | FDC |
|-------|-----------|--------------|-----|
| Calpol | Paracetamol | GSK | No |
| Dolo | Paracetamol | Micro Labs | No |
| Telma | Telmisartan | Glenmark | No |
| Telma-AM | Telmisartan + Amlodipine | Glenmark | Yes |
| Metolar | Metoprolol Succinate | Cipla | No |
| Betaloc | Metoprolol Tartrate | AstraZeneca | No |

### Phase 2: Database Integration

Expand to thousands by scraping:
- CDSCO (Central Drugs Standard Control Organization)
- IPC (Indian Pharmacopoeia Commission)
- 1mg / Pharmeasy / Netmeds datasets

---

## Exit Criteria (Phase 1)

✅ Every brand resolves to exactly **one DrugMolecule**  
✅ Every brand resolves to **one or more SaltForms**  
✅ Every DrugMolecule has **RxCUI + INN**  
✅ No MOA, trials, or guidelines attached yet  

**Status: ALL MET** ✅

---

## File Structure

```
phase1_resolution/
├── __init__.py              # Module exports
├── brand_resolver.py        # Core 5-step algorithm
├── rxnorm_client.py         # RxNorm API client
├── inn_validator.py         # WHO INN validator
├── demo_phase1.py           # Comprehensive demo
├── requirements.txt         # Dependencies
├── QUICK_REFERENCE.md       # One-page guide
└── README.md               # This file
```

---

## API Reference

### BrandResolver

```python
from phase1_resolution import BrandResolver, get_resolver

resolver = BrandResolver()  # or get_resolver()

# Main method
result = resolver.resolve(brand_string: str) -> ResolutionResult

# Helper methods
parsed = resolver.parse_brand_string(brand_string)
india_info = resolver.lookup_india_brand(brand_name)
is_valid = resolver.validate_inn(inn)
rxnorm_result = resolver.resolve_rxnorm(inn)
```

### ResolutionResult

```python
result.molecule          # DrugMolecule or None
result.salt_forms        # List[SaltForm]
result.brand             # Brand or None
result.manufacturer      # Manufacturer or None
result.confidence_score  # float (0.0-1.0)
result.rxnorm_verified   # bool
result.inn_verified      # bool
result.source_count      # int
result.errors            # List[str]
result.warnings          # List[str]

# Methods
result.is_valid()        # bool
result.is_fdc()          # bool
result.calculate_confidence()  # float
```

---

## Known Limitations

1. **Brand database:** Only 6 hardcoded examples (expandable)
2. **INN coverage:** ~100 common drugs (expandable)
3. **No fuzzy matching:** Requires exact brand name
4. **Basic parsing:** Strength/dosage extraction is simple
5. **Single country:** Only India supported (by design)

These are **acceptable for Phase 1**. Future phases will expand.

---

## Testing

```python
# Test single ingredient
result = resolver.resolve("Calpol 500 Tablet")
assert result.is_valid()
assert result.molecule.inn_name == "paracetamol"
assert result.confidence_score >= 0.7

# Test FDC
result = resolver.resolve("Telma-AM 40/5 Tablet")
assert result.is_fdc()
assert len(result.salt_forms) == 2

# Test confidence
assert result.rxnorm_verified
assert result.inn_verified
```

---

## Integration with Ontology

Phase 1 uses the updated ontology:

```python
from ontology import DrugMolecule, SaltForm, Brand, Manufacturer

# All entities follow Phase 0 ontology rules
# DrugMolecule now uses RxCUI (not ChEMBL)
# SaltForm uses molecular_variant_of
# Brand has confidence metadata
```

See [`ontology/README.md`](../ontology/README.md) for details.

---

## Next Steps

### Phase 2: Add MOA + Clinical Data

- DrugBank integration for MOA
- ClinicalTrials.gov for evidence
- FDA/EMA approvals
- Drug → BiologicalTarget → Pathway

### Future Enhancements

- Fuzzy brand name matching
- Multi-country support
- Batch processing
- API endpoint
- Confidence threshold tuning
- Performance optimization (caching)

---

## Contributing

To add a new India brand:

```python
# In brand_resolver.py, update india_brands dict:
"new_brand": {
    "ingredient": "inn_name",
    "salt": "salt_type" or None,
    "manufacturer": "COMPANY_NAME"
}
```

To add a new INN:

```python
# In inn_validator.py, update KNOWN_INNS set:
"new_inn_name",
```

---

## References

- **RxNorm API:** https://rxnav.nlm.nih.gov/RxNormAPIs.html
- **WHO INN:** https://www.who.int/teams/health-product-and-policy-standards/inn
- **CDSCO:** https://cdsco.gov.in/
- **Phase 0 Ontology:** [`../ontology/README.md`](../ontology/README.md)
- **Phase 1 Complete Doc:** [`../PHASE1_COMPLETE.md`](../PHASE1_COMPLETE.md)

---

**Phase 1 is production-ready. Identity foundation is solid. Build with confidence.** 🛡️
