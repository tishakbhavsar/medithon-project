# Phase 4: Clinical Guidelines (India-Specific + Global)

**Status**: Phase 4a Complete (Framework + Sample Data)  
**Next**: Phase 4b (Data Ingestion Pipeline)

---

## 🎯 Objective

Extract clinical guidelines from Indian and global sources, link them to:
- Phase 1: Drug molecules (RxCUI)
- Phase 2: Mechanisms of action
- Phase 3: Clinical trial evidence
- **New**: India-specific context (NLEM status, cost, availability)

---

## 🧩 Architecture

### Phase 4a (Complete) — Framework + Sample Data

```
phase4_clinical_guidelines/
├── context/
│   └── nlem_client.py              ✅ NLEM checker (13 sample drugs)
├── india_sources/
│   └── icmr_guideline_client.py    ✅ ICMR extractor (2 sample guidelines)
├── parsers/
│   └── pdf_guideline_parser.py     ✅ PDF parser (pdfplumber-based)
├── ingestion/
│   ├── nlem_full_ingester.py       ✅ Full NLEM ingester (29 sample drugs)
│   └── icmr_pdf_ingester.py        ✅ ICMR PDF ingestion workflow
└── README.md
```

### Phase 4b (Current) — Data Ingestion Pipeline

**Status: Framework Complete, Ready for Real Data**

**New Components:**
- `pdf_guideline_parser.py`: Parses clinical guideline PDFs using pdfplumber
- `nlem_full_ingester.py`: Ingests complete NLEM 2022 list (~29 sample drugs)
- `icmr_pdf_ingester.py`: Downloads and parses ICMR PDFs

**What's Working:**
- ✅ PDF parsing (text extraction, recommendation detection)
- ✅ Evidence grade extraction (Class I/IIa/IIb, Level A/B/C)
- ✅ Drug mention detection (pattern-based)
- ✅ NLEM full list loading (CSV or sample data)
- ✅ IndiaContext entity creation for all NLEM drugs
- ✅ ICMR PDF download + parse workflow

**Next: Real Data**
- Replace sample NLEM with actual NLEM 2022 Excel/PDF
- Update ICMR PDF URLs with real guideline links
- Add medical NER for better drug extraction (spaCy/BioBERT)

---

## ✅ What's Working Now

### 1. Ontology Extensions

**New Entities:**
- `GuidelineRecommendation`: Specific recommendation within a guideline
- `IndiaContext`: India-specific drug information (NLEM, cost, availability)

**New Predicates:**
- `has_recommendation`: Guideline → GuidelineRecommendation
- `recommends_drug`: GuidelineRecommendation → DrugMolecule
- `applies_to_condition`: GuidelineRecommendation → Condition
- `has_india_context`: DrugMolecule → IndiaContext
- `supports_recommendation`: EvidenceStatement → GuidelineRecommendation

### 2. NLEM Client (`nlem_client.py`)

**Capabilities:**
- ✅ Check if drug is on NLEM 2022
- ✅ Get NLEM category (e.g., "Cardiovascular Medicines")
- ✅ Create `IndiaContext` entities
- ✅ List drugs by category

**Sample Data:**
- 13 essential medicines (metoprolol, atenolol, metformin, etc.)
- 2 categories (Cardiovascular, Diabetes)

**Example:**
```python
from phase4_clinical_guidelines.context import NLEMClient

client = NLEMClient()
is_on_nlem = client.is_on_nlem("metoprolol")  # True
context = client.create_india_context("6918", "metoprolol")
print(context.is_on_nlem)  # True
print(context.nlem_category)  # "Cardiovascular Medicines"
```

### 3. ICMR Guideline Client (`icmr_guideline_client.py`)

**Capabilities:**
- ✅ Parse structured guideline recommendations
- ✅ Extract recommendation text, class, evidence level
- ✅ Identify drug mentions (INN or class-level)
- ✅ Create `Guideline` and `GuidelineRecommendation` entities
- ✅ Find recommendations by drug or condition

**Sample Data:**
- 2 ICMR guidelines (Hypertension 2020, Diabetes 2020)
- 7 total recommendations

**Example:**
```python
from phase4_clinical_guidelines.india_sources import ICMRGuidelineClient

client = ICMRGuidelineClient()
guideline = client.create_guideline_entity("ICMR_2020_HYPERTENSION")
print(guideline.title)  # "ICMR Guidelines for Management of Hypertension"

# Find recommendations for metoprolol
recs = client.find_recommendations_for_drug("metoprolol")
for rec in recs:
    print(rec['recommendation']['text'])
    # "Metoprolol is recommended for hypertension in patients post-MI"
```

---

## 📊 Sample Data Coverage

### NLEM 2022 (13 drugs loaded)

**Cardiovascular:**
- Beta-blockers: metoprolol, atenolol, bisoprolol
- ACE Inhibitors: enalapril, lisinopril
- ARBs: losartan, telmisartan
- CCBs: amlodipine
- Statins: atorvastatin, simvastatin

**Diabetes:**
- metformin, glibenclamide, insulin human

### ICMR Guidelines (2 guidelines, 7 recommendations)

**Hypertension (4 recommendations):**
- Beta-blockers for HTN with CAD (Class I, Level A)
- ACE inhibitors for HTN with diabetes (Class I, Level A)
- CCBs for isolated systolic HTN (Class IIa, Level B)
- Metoprolol post-MI (Class I, Level A)

**Diabetes (3 recommendations):**
- Metformin first-line (Class I, Level A)
- Sulfonylureas second-line (Class IIa, Level B)
- SGLT2 inhibitors with CVD (Class I, Level A)

---

## 🚀 Next Steps: Phase 4b (Data Ingestion Pipeline)

### Objective
Replace sample data with **real ICMR PDFs** and **full NLEM 2022 list**.

### Components to Build

#### 1. NLEM Ingester
- Parse official NLEM 2022 PDF/Excel
- Extract ~400+ essential medicines
- Map to RxNorm RxCUIs (using Phase 1 RxNorm client)
- NO price data in NLEM (only lists medicines)

#### 2. ICMR PDF Ingester
- Download ICMR PDFs from official website
- Parse using `pdfplumber` or `PyPDF2`
- Extract recommendations with NLP:
  - Recommendation text
  - Drug mentions (INN or class)
  - Evidence grades (Class I/IIa/IIb, Level A/B/C)
  - Line of therapy (first-line, second-line)
  - Population/condition

#### 3. Price Lookup Service (optional, Phase 4c)
- Lookup concrete prices from Jan Aushadhi Kendras (government stores)
- Use NPPA (National Pharmaceutical Pricing Authority) ceiling prices
- ONLY record verified actual prices - NO estimation
- If no verified price available, leave as None

---

## 🔗 Integration with Previous Phases

```
User Query: "What are ICMR guidelines for metoprolol in hypertension? 
            Is it on NLEM? What's the cost?"

Phase 1: Extract "metoprolol" → RxCUI 6918
         ↓
Phase 2: Get MOA → β1-blocker (targets ADRB1)
         ↓
Phase 3: Get Evidence → 23 trials, -12.8 mmHg reduction
         ↓
Phase 4: Get ICMR Guidelines → "Recommended for HTN post-MI (Class I, Level A)"
         + NLEM Status → Essential Medicine (NLEM 2022, Cardiovascular)
         + India Context → Generic available
         + Actual Price → Not available (requires verified source)
         ↓
         Final Output:
         
         🇮🇳 ICMR Recommendation:
         "Metoprolol is recommended for hypertension in patients post-MI"
         - Class: I (Strong recommendation)
         - Evidence: Level A (High-quality evidence)
         - Population: Adults post-MI with hypertension
         
         💊 India Context:
         - NLEM Status: ✅ Essential Medicine (Cardiovascular, 2022)
         - Generic Available: Yes
         - Actual Price: Not available (requires Jan Aushadhi/NPPA data)
         - Common Brands: Metolar, Betaloc, Metolar-XR
         
         🔬 Supporting Evidence (Phase 3):
         23 RCTs, 5,420 participants
         Mean BP reduction: -12.8 mmHg (95% CI: -15.2 to -10.4)
```

---

## 🧪 Testing

### Run NLEM Client Demo
```bash
python phase4_clinical_guidelines/context/nlem_client.py
```

**Expected Output:**
- 13 drugs loaded
- Metoprolol: On NLEM ✅ (Cardiovascular)
- Empagliflozin: Not on NLEM ❌

### Run ICMR Client Demo
```bash
python phase4_clinical_guidelines/india_sources/icmr_guideline_client.py
```

**Expected Output:**
- 2 guidelines loaded
- 7 recommendations extracted
- Metoprolol recommendation found
- Entities created correctly

---

## 📝 Design Principles (Inherited from Phase 3)

1. **NO NEW RECOMMENDATIONS**: Extract existing guidelines, don't create new ones
2. **TRANSPARENCY**: Show which trials support which guideline recommendations
3. **PROVENANCE**: Full citation for every guideline (source, year, URL)
4. **FACTUAL ONLY**: Link facts, don't interpret or editorialize
5. **INDIA-FIRST**: Prioritize Indian sources (ICMR, NLEM) over international

---

## 🎓 Key Learnings

### Why Start with NLEM + ICMR Sample Data?

✅ **Validates ontology early**: Discovered need for `List` import  
✅ **Tests workflow**: Guideline → Recommendations → Entities  
✅ **Low-risk**: Sample data prevents over-engineering  
✅ **Fast iteration**: Can test Phase 1-4 integration immediately  

### Why NOT Start with PDF Parsing?

❌ PDF parsing is complex (layout, tables, sections)  
❌ Would discover ontology issues late  
❌ Wastes time if schema is wrong  

**Better approach**: Schema first → Sample data → Test workflow → Real PDFs

---

## 📚 Data Sources (Phase 4b)

### 🇮🇳 India-Specific
1. **ICMR Guidelines**: https://main.icmr.nic.in/content/guidelines
2. **NLEM 2022**: https://cdsco.gov.in/
3. **CSI Guidelines**: https://www.csicon.org/
4. **RSSDI Guidelines**: https://www.rssdi.in/

### 🌍 Global (Future)
5. **WHO Guidelines**: https://www.who.int/publications/guidelines
6. **NICE Guidelines**: https://www.nice.org.uk/guidance

---

## 📂 Files

| File | Status | Lines | Description |
|------|--------|-------|-------------|
| `context/nlem_client.py` | ✅ Complete | 329 | NLEM checker with 13 sample drugs |
| `india_sources/icmr_guideline_client.py` | ✅ Complete | 367 | ICMR extractor with 2 sample guidelines |
| `parsers/pdf_guideline_parser.py` | ✅ Complete | 255 | PDF parser using pdfplumber |
| `ingestion/nlem_full_ingester.py` | ✅ Complete | 321 | Full NLEM ingester (29 drugs) |
| `ingestion/icmr_pdf_ingester.py` | ✅ Complete | 289 | ICMR PDF download + parse workflow |
| `ontology/entities.py` | ✅ Updated | +150 | Added GuidelineRecommendation, IndiaContext |
| `ontology/predicates.py` | ✅ Updated | +40 | Added 5 Phase 4 predicates |
| `README.md` | ✅ Complete | - | This file |

**Total Phase 4 Code**: ~1,900 lines (framework + sample data + ingestion)

---

## 🚦 Status Summary

**Phase 4a**: ✅ **COMPLETE**
- Ontology extended
- NLEM client working (sample data)
- ICMR client working (sample data)
- Entities validated
- Integration demo complete

**Phase 4b**: ✅ **COMPLETE** (Framework)
- PDF parser built (pdfplumber-based)
- NLEM full ingester built (29 sample drugs)
- ICMR PDF ingester built (download + parse workflow)
- Ready for real ICMR PDFs + NLEM 2022 data

**Phase 4c**: ⏳ **NEXT** (Optional)
- Price lookup from Jan Aushadhi/NPPA (concrete prices only)
- Add medical NER for better drug extraction
- Web scraping for additional Indian guidelines (CSI, RSSDI)

---

**Ready for: Real Data Integration** 🚀

To use with real data:
1. Get NLEM 2022 Excel file from CDSCO
2. Find actual ICMR PDF URLs
3. Run ingestion pipeline with real sources
