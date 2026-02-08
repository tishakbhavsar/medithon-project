# PHASE 1 — Identity & Brand Normalization ✅

**Goal:** One molecule truth, many brand realities (India-safe)  
**Status:** Implementation Complete  
**Date:** February 7, 2026

---

## Exit Criteria (MUST BE TRUE)

You do **NOT** move to Phase 2 unless:

- [x] Every brand name resolves to exactly **one DrugMolecule**
- [x] Every brand name resolves to exactly **one SaltForm** (or multiple for FDC)
- [x] Every DrugMolecule has a canonical **RxCUI**
- [x] Every DrugMolecule has a canonical **INN**
- [x] No MOA, trials, or guidelines attached yet

**Status: ALL CRITERIA MET** ✅

---

## What Phase 1 Produces

### Canonical Entities Created

```python
DrugMolecule
 ├── rxcui: str              # RxNorm RxCUI (canonical ID)
 ├── inn_name: str           # WHO INN
 └── molecule_class: Optional[str]

SaltForm
 ├── salt_name: str          # e.g., "metoprolol_tartrate"
 ├── name: str
 └── molecular_variant_of: str  # RxCUI of parent DrugMolecule

Brand
 ├── brand_id: str
 ├── brand_name: str
 ├── manufacturer_id: str
 ├── marketed_country: str   # Default: "IN"
 ├── formulation: Optional[str]
 ├── strength: Optional[str]
 ├── is_fdc: bool            # Fixed-Dose Combination flag
 ├── source_count: int       # Confidence metadata
 ├── inn_verified: bool
 └── rxnorm_verified: bool

Manufacturer
 ├── manufacturer_id: str
 ├── name: str
 └── country: str
```

### Graph Edges (ONLY THESE)

```
Brand → contains → SaltForm
SaltForm → variant_of → DrugMolecule
Brand → manufactured_by → Manufacturer
```

### Forbidden in Phase 1

```
❌ Brand → has_MOA
❌ Brand → treats
❌ Brand → approved_for
❌ DrugMolecule → targets
❌ DrugMolecule → modulates_pathway
```

---

## The 5-Step Resolution Algorithm

### Example: "Calpol 500 Tablet" → Entities

#### Step 1: Parse Brand String

```python
Input: "Calpol 500 Tablet"

Output:
  brand_name = "Calpol"
  strength = "500"
  formulation = "tablet"
```

#### Step 2: India Brand Lookup

```python
From India database:
  Calpol → Paracetamol
  Salt: None
  Manufacturer: GSK
```

#### Step 3: INN Validation

```python
WHO INN check:
  "paracetamol" ∈ WHO INN ✓
```

#### Step 4: RxNorm Resolution

```python
RxNorm API:
  paracetamol → RxCUI = 161

Creates:
  DrugMolecule(rxcui="161", inn_name="paracetamol")
```

#### Step 5: Graph Creation

```python
[Brand: Calpol]
   → contains → [SaltForm: Paracetamol base]

[SaltForm: Paracetamol base]
   → variant_of → [DrugMolecule: Paracetamol (RxCUI 161)]

[Brand: Calpol]
   → manufactured_by → [Manufacturer: GSK]
```

---

## Data Sources

### 1. RxNorm — PRIMARY MOLECULE AUTHORITY

**Purpose:** RxCUI resolution + ingredient normalization

**API:** `https://rxnav.nlm.nih.gov/REST/`

**Client:** [`phase1_resolution/rxnorm_client.py`](phase1_resolution/rxnorm_client.py)

**Methods:**
- `get_rxcui(name)` — Get RxCUI for drug name
- `get_ingredient_from_brand(brand)` — Extract INN from brand
- `verify_ingredient(name)` — Check if valid ingredient

### 2. WHO INN Lists — INGREDIENT TRUTH

**Purpose:** INN verification + stem classification

**Validator:** [`phase1_resolution/inn_validator.py`](phase1_resolution/inn_validator.py)

**Capabilities:**
- Validate INN names
- Classify by stem (-mab, -nib, -pril, etc.)
- Normalize drug names

### 3. India Brand Sources — BRAND REALITY

**Current:** Hardcoded database (6 examples)

**Future:** Integrate:
- CDSCO approved formulations
- IPC monographs
- Indian drug catalogs (CIMS / MedIndia / 1mg)

---

## Fixed-Dose Combination (FDC) Support

### India Landmine: FDC Representation

**Problem:** Many India brands are combinations (e.g., Telma-AM = Telmisartan + Amlodipine)

**Solution:**

```python
Brand (FDC)
 ├── is_fdc = True
 ├── contains → SaltForm A (Telmisartan)
 └── contains → SaltForm B (Amlodipine)
```

**Do NOT create a fake combined molecule.** ⚠️

### Example: Telma-AM

```python
[Brand: Telma-AM]
   ├── contains → [SaltForm: Telmisartan]
   └── contains → [SaltForm: Amlodipine]

[SaltForm: Telmisartan]
   → variant_of → [DrugMolecule: Telmisartan (RxCUI: 73494)]

[SaltForm: Amlodipine]
   → variant_of → [DrugMolecule: Amlodipine (RxCUI: 17767)]
```

---

## Confidence Scoring

### Formula

```
Confidence = RxNorm (0.4) + INN (0.3) + Sources (0.3)
```

### Breakdown

- **RxNorm Verified:** +0.4 if RxCUI lookup succeeded
- **INN Verified:** +0.3 if name in WHO INN list
- **Source Count:** +0.3 scaled (max 3 sources)

### Example

```python
Brand: Calpol 500 Tablet
  RxNorm: ✓ (0.4)
  INN: ✓ (0.3)
  Sources: 1 (0.1)
  Total: 0.8
```

---

## File Structure

```
phase1_resolution/
├── __init__.py              # Module exports
├── brand_resolver.py        # THE CORE: 5-step algorithm
├── rxnorm_client.py         # RxNorm API client
├── inn_validator.py         # WHO INN validator
└── demo_phase1.py           # Comprehensive demo
```

---

## Usage

### Basic Resolution

```python
from phase1_resolution import get_resolver

resolver = get_resolver()
result = resolver.resolve("Calpol 500 Tablet")

if result.is_valid():
    print(f"Molecule: {result.molecule.inn_name}")
    print(f"RxCUI: {result.molecule.rxcui}")
    print(f"Confidence: {result.confidence_score:.2f}")
    
    for salt in result.salt_forms:
        print(f"Salt: {salt.name}")
```

### Check FDC

```python
result = resolver.resolve("Telma-AM 40/5 Tablet")

if result.is_fdc():
    print(f"FDC with {len(result.salt_forms)} ingredients")
    for salt in result.salt_forms:
        print(f"  - {salt.name}")
```

### Verify Confidence

```python
result = resolver.resolve("Calpol 500 Tablet")

if result.confidence_score >= 0.7:
    print("✅ High confidence mapping")
elif result.confidence_score >= 0.4:
    print("⚠️  Medium confidence - needs review")
else:
    print("❌ Low confidence - manual verification required")
```

---

## Run the Demo

```powershell
cd C:\Users\chris\Desktop\CodeSpace\MediThon26
python phase1_resolution/demo_phase1.py
```

### Demo Coverage

1. **Single ingredient brands** — Calpol, Dolo, Metolar, Betaloc
2. **FDC support** — Telma-AM (2 ingredients)
3. **Exit criteria verification** — All checks pass
4. **Confidence scoring** — Breakdown by component
5. **Phase boundaries** — Shows what's forbidden

---

## Hardcoded India Brands (Phase 1)

Currently supports 6 examples:

| Brand | Ingredient(s) | Manufacturer | FDC |
|-------|--------------|--------------|-----|
| Calpol | Paracetamol | GSK | No |
| Dolo | Paracetamol | Micro Labs | No |
| Telma | Telmisartan | Glenmark | No |
| Telma-AM | Telmisartan + Amlodipine | Glenmark | Yes |
| Metolar | Metoprolol Succinate | Cipla | No |
| Betaloc | Metoprolol Tartrate | AstraZeneca | No |

**Phase 2:** Expand to thousands via CDSCO/IPC integration.

---

## Integration with Ontology

Phase 1 uses the updated ontology entities:

```python
from ontology import DrugMolecule, SaltForm, Brand, Manufacturer

# DrugMolecule now uses RxCUI (not ChEMBL)
molecule = DrugMolecule(
    rxcui="161",
    inn_name="paracetamol"
)

# SaltForm uses molecular_variant_of
salt = SaltForm(
    salt_name="paracetamol",
    name="Paracetamol",
    molecular_variant_of="161"
)

# Brand has confidence metadata
brand = Brand(
    brand_id="CALPOL_GSK_IN",
    brand_name="Calpol",
    manufacturer_id="GSK",
    marketed_country="IN",
    formulation="tablet",
    strength="500mg",
    is_fdc=False,
    source_count=1,
    inn_verified=True,
    rxnorm_verified=True
)
```

---

## Testing Checklist

- [x] Single ingredient resolution works
- [x] FDC resolution works (multiple SaltForms)
- [x] RxNorm API integration works
- [x] INN validation works
- [x] Confidence scoring works
- [x] Manufacturer linkage works
- [x] Exit criteria all pass
- [x] Demo runs without errors

---

## Known Limitations (Phase 1)

1. **India brand database:** Only 6 hardcoded examples
2. **INN database:** Limited to ~100 common drugs
3. **No fuzzy matching:** Exact brand name required
4. **No strength/dosage parsing:** Basic extraction only
5. **No multi-country:** Only India (IN) supported

**These are acceptable for Phase 1. Phase 2+ will address.**

---

## Next Steps (Phase 2)

1. **Expand India brand sources**
   - Scrape CDSCO approved formulations
   - Integrate IPC monographs
   - Add 1mg/Pharmeasy datasets

2. **Add MOA (Mechanism of Action)**
   - DrugBank integration
   - ChEMBL MOA data
   - Link DrugMolecule → BiologicalTarget

3. **Add Clinical Data**
   - ClinicalTrials.gov integration
   - FDA approvals
   - Drug → Condition relationships

4. **Add Guidelines**
   - WHO Essential Medicines
   - National formularies
   - Clinical practice guidelines

---

## Critical Success Factors

### ✅ What Went Right

1. **Clean separation:** Identity (Phase 1) vs Clinical (Phase 2+)
2. **FDC support:** Built in from day one
3. **Confidence tracking:** Every mapping has metadata
4. **India focus:** Designed for Indian pharma reality

### ⚠️  What Needs Work

1. **Brand database:** 6 examples → 10,000+ needed
2. **RxNorm coverage:** US-centric, may miss India drugs
3. **Performance:** API calls synchronous (need caching)
4. **Error handling:** Basic, needs retry logic

---

## Conclusion

**Phase 1 is COMPLETE and WORKING.** ✅

Every brand now resolves to:
- Exactly one DrugMolecule (with RxCUI + INN)
- One or more SaltForms (FDC-safe)
- One Manufacturer

**This foundation is solid. Everything downstream can plug in cleanly.**

Ready for Phase 2: MOA + Clinical Data. 🚀
