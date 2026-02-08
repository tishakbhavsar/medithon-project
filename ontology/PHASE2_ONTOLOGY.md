# Phase 2 Ontology Extension — MOA & Pharmacology

**Status:** ✅ Implemented  
**Date:** February 7, 2026

---

## Design Decisions

### Decision 1: MOA Storage Strategy
**Chosen:** Option B — Separate `MOAFact` entity with provenance

**Rationale:**
- Auditability: Every MOA claim has traceable source (openFDA/DailyMed/PubMed)
- Confidence scoring: Each fact has quality metrics (0.0-1.0)
- Multi-source support: Can store conflicting MOAs from different sources
- Separation of concerns: `DrugMolecule` stays clean, `MOAFact` handles biology

**Rejected:** Option A (direct fields on DrugMolecule) — loses provenance tracking

---

### Decision 2: BiologicalTarget Entity
**Chosen:** Do NOT modify existing `BiologicalTarget`

**Rationale:**
- `BiologicalTarget` is reusable across drugs (beta-1 receptor targeted by many drugs)
- Adding `interaction_type` to target would pollute it with drug-specific semantics
- Keeps Phase 0 entity unchanged (backward compatible)

**Example:**
```python
BiologicalTarget(
    uniprot_id="P08588",
    name="Beta-1 adrenergic receptor",
    target_type="receptor"
)
# Used by metoprolol (inhibits), dobutamine (activates), etc.
```

---

### Decision 3: Interaction Type Placement
**Chosen:** Store `interaction_type` on `MOAFact` (relationship-level)

**Rationale:**
- Interaction is drug→target specific, not target property
- Same target can be inhibited by one drug, activated by another
- Enables queries like "find all drugs that inhibit P08588"

**Graph structure:**
```
DrugMolecule(metoprolol)
  → has_moa → MOAFact(interaction_type="inhibits", confidence=0.9)
    → moa_targets → BiologicalTarget(P08588)

DrugMolecule(dobutamine)
  → has_moa → MOAFact(interaction_type="activates", confidence=0.85)
    → moa_targets → BiologicalTarget(P08588)
```

---

## New Entities

### MOAFact
**Purpose:** Captures a single MOA claim with full provenance

**Fields:**
```python
@dataclass
class MOAFact(BaseEntity):
    moa_fact_id: str              # Hash-based unique ID
    drug_rxcui: str               # Reference to DrugMolecule
    target_id: Optional[str]      # Reference to BiologicalTarget (UniProt ID)
    pathway_id: Optional[str]     # Reference to Pathway
    
    # MOA semantics
    interaction_type: str         # "inhibits", "activates", "blocks", "agonizes", "antagonizes"
    
    # Provenance
    source: str                   # "openFDA", "DailyMed", "PubMed"
    source_id: str                # SPL ID, PMID, etc.
    source_date: Optional[str]
    
    # Quality
    confidence: float             # 0.0 to 1.0
    extraction_method: Optional[str]  # "structured_field", "nlp_extraction"
    
    # Verification
    raw_moa_text: Optional[str]   # Original text from source
```

**Canonical ID:** `SHA-256(drug_rxcui | target_id | interaction_type | source_id)[:16]`

**Methods:**
- `is_high_confidence()`: Returns True if confidence ≥ 0.7
- `is_from_regulatory_source()`: Returns True if source is FDA/EMA/DailyMed

---

## New Predicates

### has_moa
- **Domain:** `DrugMolecule`
- **Range:** `MOAFact`
- **Description:** Links molecule to its mechanism of action facts
- **Cardinality:** 1-to-many (drug can have multiple MOAs from different sources)

### moa_targets
- **Domain:** `MOAFact`
- **Range:** `BiologicalTarget`
- **Description:** Links MOA fact to the biological target (interaction_type on MOAFact)
- **Cardinality:** Many-to-1 (many MOA facts can reference same target)

### moa_affects_pathway
- **Domain:** `MOAFact`
- **Range:** `Pathway`
- **Description:** Links MOA fact to affected biological pathway
- **Cardinality:** Many-to-1

---

## Phase 2 Constraints

### Allowed Triples
```python
✅ DrugMolecule → has_moa → MOAFact
✅ MOAFact → moa_targets → BiologicalTarget
✅ MOAFact → moa_affects_pathway → Pathway
```

### Forbidden Triples
```python
❌ Brand → has_moa (brands don't have MOA, molecules do)
❌ DrugMolecule → targets (use has_moa → MOAFact → moa_targets)
❌ DrugMolecule → treats (Phase 3, not Phase 2)
❌ DrugMolecule → approved_for (Phase 3, not Phase 2)
```

---

## Graph Example: Metoprolol MOA

```
DrugMolecule
  rxcui: "221124"
  inn_name: "metoprolol"
    ↓ has_moa
MOAFact
  moa_fact_id: "8cb7d643059e092e"
  drug_rxcui: "221124"
  target_id: "P08588"
  interaction_type: "inhibits"  ← KEY: Interaction stored here
  source: "openFDA"
  source_id: "SPL-ABC123"
  confidence: 0.9
  raw_moa_text: "Metoprolol is a selective beta-1 adrenergic receptor blocker..."
    ↓ moa_targets
BiologicalTarget
  uniprot_id: "P08588"
  name: "Beta-1 adrenergic receptor"
  target_type: "receptor"
```

---

## Validation Tests

**Test 1: Entity creation**
```python
✅ MOAFact entity imports successfully
✅ Generated MOA ID: 8cb7d643059e092e
✅ Created MOAFact with confidence: 0.9
✅ Is high confidence: True
✅ Is regulatory source: True
```

**Test 2: Predicate validation**
```python
✅ Phase 2 predicates added: ['has_moa', 'moa_targets', 'moa_affects_pathway']
✅ All Phase 2 triple validations passed
```

---

## Next Steps (Part 2: API Clients)

Now that ontology is locked, we can discuss:

1. **openFDA Client** — How to fetch SPL documents and extract MOA fields
2. **DailyMed Client** — Fallback for complete XML parsing
3. **PubMed Client** — Entrez API for literature-based MOA
4. **RxCUI → SPL Mapping** — Strategy for finding drug labels

**Question for Part 2:** Should we build a unified `PharmacologyDataSource` interface with 3 implementations (openFDA/DailyMed/PubMed), or separate clients?
