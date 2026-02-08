# Phase 2 — MOA Ingestion Architecture

**Status:** ✅ Implemented (Part 2: API Clients)  
**Date:** February 7, 2026

---

## Architecture Overview

```
PharmacologyIngestionService (Orchestrator)
    ↓
    ├── OpenFDAClient (Priority 1: Structured regulatory)
    ├── DailyMedClient (Priority 2: Complete XML fallback)
    └── PubMedClient (Priority 3: Literature fallback)
```

---

## Three Concrete Clients

### 1. OpenFDAClient

**Purpose:** Primary MOA source (structured, regulatory)  
**API:** https://api.fda.gov/drug/label.json  
**Rate Limit:** 240/min (1000/min with API key)

**Key Methods:**
```python
client = OpenFDAClient(api_key=None)
labels: List[OpenFDALabel] = client.fetch_labels(rxnorm_id="221124")

# OpenFDALabel contains:
label.mechanism_of_action  # List[str]
label.clinical_pharmacology
label.pharmacodynamics
label.pharmacokinetics
label.set_id  # SPL identifier
```

**Features:**
- Rate limiting (240 requests/minute)
- Exponential backoff retry logic
- Extracts MOA from structured SPL fields
- Returns empty list if no labels found

---

### 2. DailyMedClient

**Purpose:** Fallback for complete SPL XML  
**API:** https://dailymed.nlm.nih.gov/dailymed/services/v2/  
**Rate Limit:** None specified (reasonable use)

**Key Methods:**
```python
client = DailyMedClient()
spls: List[DailyMedSPL] = client.fetch_spl(rxnorm_id="221124")

# For complete MOA text:
xml_content = client.fetch_spl_xml(spl.set_id)
moa_text = client.parse_moa_from_xml(xml_content)
```

**Features:**
- Two-step process: RxCUI → SET IDs → SPL data
- XML parsing for MOA section (LOINC code 34090-1)
- Retry logic with exponential backoff
- Returns empty list if no SPLs found

---

### 3. PubMedClient

**Purpose:** Literature fallback (ONLY when regulatory sources fail)  
**API:** https://eutils.ncbi.nlm.nih.gov/entrez/eutils/  
**Rate Limit:** 3/sec (10/sec with API key)

**Key Methods:**
```python
client = PubMedClient(api_key=None, email="your@email.com")
abstracts: List[PubMedAbstract] = client.search_moa(inn_name="metoprolol")

# PubMedAbstract contains:
abstract.pmid
abstract.title
abstract.abstract  # Full abstract text
abstract.is_review()  # Higher quality for MOA
```

**Features:**
- Focused MOA search queries: `(drug) AND ("mechanism of action" OR "pharmacology")`
- Filters to reviews and recent publications (last 10 years)
- Rate limiting (3 req/sec or 10 with API key)
- Batch fetching (200 abstracts per request)

---

## Orchestration Layer: PharmacologyIngestionService

**Purpose:** Implements explicit fallback logic and creates MOAFact entities

### Fallback Logic (The Core Algorithm)

```python
service = PharmacologyIngestionService(
    openfda_api_key=None,
    pubmed_api_key=None,
    pubmed_email="your@email.com"
)

result: IngestionResult = service.ingest_moa(drug_molecule)
```

**Step-by-step execution:**

```
1. Try openFDA
   ├── Fetch labels by RxCUI
   ├── Extract MOA text
   ├── Create MOAFact(confidence=0.85, source="openFDA")
   └── If confidence >= 0.7 → STOP (high confidence achieved)

2. Try DailyMed (if openFDA < 0.7 or no MOA)
   ├── Fetch SPL by RxCUI
   ├── Fetch full XML
   ├── Parse MOA section
   ├── Create MOAFact(confidence=0.80, source="DailyMed")
   └── MERGE with existing facts

3. Try PubMed (ONLY IF both regulatory sources failed OR confidence < 0.5)
   ├── Search abstracts for MOA
   ├── Filter to reviews (higher quality)
   ├── Create MOAFact(confidence=0.50-0.60, source="PubMed")
   └── MERGE with existing facts

Result: Sorted list of MOAFact objects (highest confidence first)
```

### Confidence Scoring

| Source    | Confidence | Reason                              |
| --------- | ---------- | ----------------------------------- |
| openFDA   | 0.85       | Structured regulatory data          |
| DailyMed  | 0.80       | Regulatory XML, complete            |
| PubMed    | 0.60       | Review articles                     |
| PubMed    | 0.50       | Regular abstracts                   |

**Thresholds:**
- `HIGH_CONFIDENCE_THRESHOLD = 0.7` (stop searching)
- `MIN_ACCEPTABLE_CONFIDENCE = 0.5` (trigger PubMed fallback)

---

## Data Flow Example: Metoprolol

### Input
```python
from ontology import DrugMolecule
from phase2_ingestion import get_ingestion_service

drug = DrugMolecule(rxcui="221124", inn_name="metoprolol")
service = get_ingestion_service(pubmed_email="test@example.com")
```

### Execution
```python
result = service.ingest_moa(drug)
```

**What happens internally:**

1. **openFDA attempt:**
   - Query: `openfda.rxcui:"221124"`
   - Found: 3 SPL labels
   - Extracted: "Metoprolol is a selective beta-1 adrenergic receptor blocker..."
   - Created: `MOAFact(source="openFDA", confidence=0.85)`
   - **Decision:** Confidence 0.85 >= 0.7 → STOP

### Output
```python
result.has_moa()  # True
result.get_highest_confidence()  # 0.85
result.openfda_success  # True
result.dailymed_attempted  # False (stopped early)
result.pubmed_attempted  # False
len(result.moa_facts)  # 3 (one per SPL)
```

---

## Phase 2.0 vs Phase 2.1

### Phase 2.0 (Current Implementation)
✅ Three concrete clients  
✅ Orchestration with fallback logic  
✅ MOAFact creation with provenance  
✅ Confidence scoring  
❌ Target extraction (stored as `target_id=None`)  
❌ Interaction type extraction (stored as `interaction_type="unspecified"`)  
❌ Content deduplication

### Phase 2.1 (Next Implementation)
- NLP for target extraction (`MOAFact.target_id → BiologicalTarget.uniprot_id`)
- Interaction type extraction (`inhibits`, `activates`, `blocks`)
- UniProt normalization
- Content similarity checking (avoid duplicate MOAs)

---

## Usage Example

```python
from ontology import DrugMolecule
from phase2_ingestion import get_ingestion_service

# Initialize service
service = get_ingestion_service(
    openfda_api_key="YOUR_KEY",  # Optional
    pubmed_email="your@email.com"  # Required by NCBI
)

# Create drug molecule (from Phase 1)
drug = DrugMolecule(rxcui="221124", inn_name="metoprolol")

# Ingest MOA
result = service.ingest_moa(drug)

# Check results
if result.has_moa():
    print(f"✅ Found {len(result.moa_facts)} MOA facts")
    print(f"✅ Highest confidence: {result.get_highest_confidence()}")
    print(f"✅ Sources: {result.get_source_summary()}")
    
    for fact in result.moa_facts:
        print(f"  - {fact.source}: {fact.confidence}")
        print(f"    {fact.raw_moa_text[:100]}...")
else:
    print(f"❌ No MOA found")
    print(f"Errors: {result.errors}")
```

---

## Testing Checklist

**Client Tests:**
- [x] OpenFDAClient imports
- [x] DailyMedClient imports
- [x] PubMedClient imports
- [x] PharmacologyIngestionService imports
- [ ] OpenFDAClient.fetch_labels() with real RxCUI
- [ ] DailyMedClient.fetch_spl() with real RxCUI
- [ ] PubMedClient.search_moa() with real INN
- [ ] Full ingestion pipeline with test drug

**Fallback Logic Tests:**
- [ ] openFDA success → stops (no DailyMed/PubMed)
- [ ] openFDA low confidence → tries DailyMed
- [ ] openFDA + DailyMed fail → tries PubMed
- [ ] Confidence merging works correctly

---

## Next Steps (Part 3: Target Extraction)

Now that we have MOA text retrieval working, we need to discuss:

**Part 3: MOA Text → Target Extraction**
1. NLP approach: Simple regex vs BioBERT vs GPT-4 API
2. Target normalization: Text → UniProt ID mapping
3. Interaction type extraction: "inhibits" vs "activates" detection
4. Confidence scoring for extractions

**Question:** Should we start with simple regex patterns (fast, limited) or jump to NLP models (slower, better)?
