# Phase 1 Quick Reference

## One-Line Summary
**Brand name → DrugMolecule + SaltForm (with confidence)**

---

## The Core Algorithm

```
Input: "Calpol 500 Tablet"

Step 1: Parse       → brand="Calpol", strength="500", form="tablet"
Step 2: India DB    → ingredient="paracetamol", mfr="GSK"
Step 3: INN Check   → paracetamol ∈ WHO INN ✓
Step 4: RxNorm      → paracetamol = RxCUI 161
Step 5: Graph       → Create entities + relationships

Output: DrugMolecule(rxcui=161, inn=paracetamol) + SaltForm + Brand + Mfr
```

---

## Usage (3 Lines)

```python
from phase1_resolution import get_resolver

resolver = get_resolver()
result = resolver.resolve("Calpol 500 Tablet")
```

---

## Check Success

```python
if result.is_valid():
    print(f"✅ {result.molecule.inn_name} (RxCUI: {result.molecule.rxcui})")
    print(f"Confidence: {result.confidence_score:.2f}")
else:
    print(f"❌ {result.errors}")
```

---

## Check FDC

```python
if result.is_fdc():
    print(f"FDC with {len(result.salt_forms)} ingredients")
```

---

## Allowed Graph Edges

```
✅ Brand → contains → SaltForm
✅ SaltForm → variant_of → DrugMolecule
✅ Brand → manufactured_by → Manufacturer
```

---

## Forbidden (Phase 1)

```
❌ Brand → treats
❌ Brand → has_MOA
❌ DrugMolecule → targets
```

---

## Exit Criteria

- [x] Every brand → 1 DrugMolecule
- [x] Every brand → 1+ SaltForm
- [x] Every DrugMolecule has RxCUI + INN
- [x] No MOA/clinical data yet

---

## Files

- `brand_resolver.py` — Core algorithm
- `rxnorm_client.py` — RxNorm API
- `inn_validator.py` — WHO INN check
- `demo_phase1.py` — Comprehensive demo

---

## Run Demo

```bash
python phase1_resolution/demo_phase1.py
```

---

## Confidence Formula

```
Score = RxNorm(0.4) + INN(0.3) + Sources(0.3)
```

- High: ≥ 0.7
- Medium: 0.4-0.7
- Low: < 0.4

---

## Known Brands (Phase 1)

- Calpol (Paracetamol)
- Dolo (Paracetamol)
- Telma (Telmisartan)
- Telma-AM (Telmisartan + Amlodipine) ← FDC
- Metolar (Metoprolol Succinate)
- Betaloc (Metoprolol Tartrate)

---

## Next: Phase 2

Add MOA, targets, pathways, clinical trials, guidelines.
