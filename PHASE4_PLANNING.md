# Phase 4: Clinical Guideline Layer - Planning Document
## 🇮🇳 INDIA-SPECIFIC + 🌍 GLOBAL COVERAGE

## 🎯 Overview

**Phase 4** synthesizes data from all previous phases into structured clinical guidelines that link drugs to evidence-based recommendations from **both Indian AND global sources**, enabling comparison and comprehensive clinical decision support.

## 📊 What We Have So Far

### Phase 1: Drug Extraction ✅
- **Output**: Drug entities (RxCUI, names, brands)
- **Source**: RxNorm API
- **Example**: Metoprolol (RxCUI: 6918), Brand: Lopressor

### Phase 2: Mechanism of Action (MOA) ✅
- **Output**: Drug → Target → Pathway relationships
- **Source**: OpenFDA Drug Labels
- **Example**: Metoprolol → β1-adrenergic receptor → Reduced cardiac output

### Phase 3: Evidence & Trials ✅
- **Output**: Clinical trials, outcomes, evidence statements
- **Sources**: ClinicalTrials.gov + PubMed
- **Principle**: ONLY facts, NO interpretations
- **Example**: Trial NCT00001111 showed -12.4 mmHg BP reduction (p=0.023)

### Phase 4: Clinical Guidelines → **TO BE BUILT**
- **Output**: Structured guideline entities linking drugs to recommendations
- **Sources**: TBD (see options below)
- **Purpose**: Connect drugs to authoritative clinical recommendations

## 🤔 The Core Question for Phase 4

**What should Phase 4 actually DO?**

We have several options:

### Option A: **Guideline Extraction & Linking** (Recommended)
Extract existing clinical guidelines from authoritative sources and link them to drugs/conditions.

**Data Sources:**
1. **National Guideline Clearinghouse (NGC)** - archived but has historical data
2. **NICE (UK National Institute for Health and Care Excellence)** - https://www.nice.org.uk/guidance
3. **AHA/ACC (American Heart Association/American College of Cardiology)** - cardiovascular guidelines
4. **WHO Essential Medicines List** - https://www.who.int/
5. **UpToDate API** (if available/licensed)
6. **Web scraping** - structured guideline websites

**Entities Created:**
- `Guideline` - already in ontology
- Links via `guideline_recommended_for` predicate (Drug → Guideline)

**Example Output:**
```
Guideline:
  guideline_id: "ICMR_2020_HYPERTENSION"
  title: "ICMR Guidelines for Management of Hypertension"
  source: "Indian Council of Medical Research (ICMR)"
  year: 2020
  country: "India"
  recommendations: [
    {
      drug: "Metoprolol",
      condition: "Hypertension",
      recommendation_class: "First-line for patients with CAD",
      evidence_level: "Strong evidence",
      cost_consideration: "Available as generic, affordable",
      availability: "NLEM 2022 - Essential Medicine",
      india_specific_notes: "Consider lower starting dose in Indian population due to lower average body weight"
    }
  ]
```

**Pros:**
- Uses authoritative sources
- Structured, validated data
- Clinically actionable
- Fits existing ontology

**Cons:**
- May require API access or web scraping
- Guidelines may be PDF-based (harder to parse)
- Updates required as guidelines change

---

### Option B: **Evidence-to-Recommendation Synthesis**
Use Phase 3 evidence to generate recommendation summaries (NOT new guidelines, just summaries).

**Approach:**
- Aggregate Phase 3 trials/evidence by drug + condition
- Calculate metrics: number of trials, sample sizes, effect sizes, consistency
- Generate structured summaries (still FACTUAL, no new recommendations)

**Example Output:**
```
EvidenceSummary:
  drug: "Metoprolol"
  condition: "Hypertension"
  total_trials: 23
  total_participants: 5,420
  primary_outcome: "Systolic BP reduction"
  mean_effect: -12.8 mmHg (95% CI: -15.2 to -10.4)
  consistency: "High" (I² = 15%)
  referenced_guidelines: ["AHA_ACC_2017", "NICE_NG136"]
```

**Pros:**
- Uses existing Phase 3 data
- No external APIs needed
- Fact-based summaries

**Cons:**
- NOT actual clinical guidelines
- Doesn't provide recommendation classes (I, IIa, IIb, III)
- Limited clinical utility without guideline context

---

### Option C: **Guideline-Evidence Integration** (Most Comprehensive)
Combine Options A + B: Extract guidelines AND link them to Phase 3 evidence.

**Approach:**
1. Extract guidelines from authoritative sources
2. Link guidelines to drugs/conditions
3. Map guideline recommendations to supporting Phase 3 evidence
4. Show "evidence strength" by counting supporting trials

**Example Output:**
```
Guideline:
  guideline_id: "ICMR_2020_HYPERTENSION"
  recommendation: "Beta-blockers recommended for hypertension with CAD"
  recommendation_class: "First-line therapy"
  evidence_level: "Strong evidence"
  country: "India"
  
  supporting_evidence: [
    ClinicalTrial NCT00001111: -12.4 mmHg (p=0.023)
    ClinicalTrial NCT00002222: -11.8 mmHg (p=0.011)
    Meta-analysis PMID12345678: -12.1 mmHg (95% CI: -14.2 to -10.0)
  ]
  
  evidence_metrics:
    total_trials: 23
    total_participants: 5,420
    consistency_score: 0.85
    
  india_context:
    nlem_status: "Essential Medicine (NLEM 2022)"
    generic_available: true
    avg_cost_per_month: "₹50-150"
    availability_score: "Widely available"
```

**Pros:**
- Most complete picture
- Links authoritative guidelines to supporting evidence
- Shows evidence strength
- Clinically actionable + transparent

**Cons:**
- Most complex to implement
- Requires both guideline extraction AND evidence mapping
- Matching guidelines to trials may be inexact

---

## 🏗️ Recommended Architecture (Option C)

### Components

```
phase4_clinical_guidelines/
├── __init__.py                          # Module exports
├── README.md                            # Documentation
│
├── india_sources/                       # 🇮🇳 India-specific guideline extractors
│   ├── __init__.py
│   ├── icmr_guideline_client.py        # ICMR guidelines scraper ⭐
│   ├── nlem_client.py                  # National List of Essential Medicines ⭐
│   ├── csi_guideline_client.py         # Cardiological Society of India
│   ├── rssdi_guideline_client.py       # Diabetes guidelines (India)
│   └── nhp_scraper.py                  # National Health Portal scraper
│
├── global_sources/                      # 🌍 Global guideline extractors
│   ├── __init__.py
│   ├── who_guidelines_client.py        # WHO guidelines ⭐
│   ├── nice_guideline_client.py        # UK NICE guidelines ⭐
│   ├── aha_guideline_client.py         # American Heart Association
│   └── ada_guideline_client.py         # American Diabetes Association
│
├── parsers/                             # PDF and web parsers
│   ├── __init__.py
│   ├── pdf_guideline_parser.py         # Generic PDF parser (for ICMR, CSI, etc.)
│   ├── web_guideline_scraper.py        # Web scraping utilities
│   └── structured_extractor.py         # Extract recommendations from text
│
├── linkers/                             # Link guidelines to evidence
│   ├── __init__.py
│   ├── evidence_linker.py              # Link to Phase 3 trials/studies
│   ├── drug_linker.py                  # Link to Phase 1 drugs
│   └── moa_linker.py                   # Link to Phase 2 mechanisms
│
├── context/                             # India-specific enrichment
│   ├── __init__.py
│   ├── india_context_enricher.py       # Add NLEM status, availability ⭐
│   ├── price_lookup.py                 # Lookup concrete prices (₹) - NO estimation
│   └── availability_checker.py         # Check generic availability
│
├── comparison/                          # Compare Indian vs Global
│   ├── __init__.py
│   ├── guideline_comparator.py         # Compare recommendations ⭐
│   └── alignment_analyzer.py           # Show where guidelines align/differ
│
├── validation/                          # Validate extracted guidelines
│   ├── __init__.py
│   └── guideline_validator.py          # Check for quality/completeness
│
├── guideline_extraction_service.py      # Main orchestration service
├── demo_phase4_guidelines.py            # Demo script
└── test_phase4_comprehensive.py         # Comprehensive tests
```

### Key Components Explained

#### 1. **India Sources** (🇮🇳 Tier 1)
Extract guidelines from Indian authorities:
- **icmr_guideline_client.py**: Parse ICMR PDF guidelines, extract recommendations with evidence grades
- **nlem_client.py**: Check if drugs are on National Essential Medicines List (affordability indicator)
- **csi_guideline_client.py**: Extract Cardiology Society of India recommendations
- **rssdi_guideline_client.py**: Extract diabetes guidelines specific to Indian population
- **nhp_scraper.py**: Scrape National Health Portal for treatment protocols

#### 2. **Global Sources** (🌍 Tier 1)
Extract guidelines from international authorities:
- **who_guidelines_client.py**: WHO global standards (often basis for Indian guidelines)
- **nice_guideline_client.py**: UK evidence-based guidelines (gold standard methodology)
- **aha_guideline_client.py**: American cardiology guidelines (compare with CSI)
- **ada_guideline_client.py**: American diabetes guidelines (compare with RSSDI)

#### 3. **Parsers**
Handle various formats:
- **pdf_guideline_parser.py**: Parse PDF documents (most Indian guidelines)
- **web_guideline_scraper.py**: Scrape structured web content (NICE, WHO)
- **structured_extractor.py**: Use NLP to extract:
  - Recommendation text
  - Evidence grade (Class I/II/III, Level A/B/C)
  - Target population
  - Conditions

#### 4. **Linkers**
Connect guidelines to existing knowledge:
- **evidence_linker.py**: Link guideline recommendations to Phase 3 trials/studies
- **drug_linker.py**: Link recommendations to Phase 1 drug entities
- **moa_linker.py**: Link to Phase 2 mechanisms of action

#### 5. **Context Enrichment** (🇮🇳 India-specific)
Add Indian context:
- **india_context_enricher.py**: Main enrichment orchestrator
  - Check NLEM status (is drug on essential medicines list?)
  - Estimate cost in Indian Rupees (₹)
  - Check generic availability
  - Add population-specific notes (e.g., "higher diabetes prevalence in India")
- **cost_estimator.py**: Estimate treatment costs based on Indian pricing
- **availability_checker.py**: Check if drug is widely available in India

#### 6. **Comparison Engine** (🇮🇳 vs 🌍)
Compare Indian and global guidelines:
- **guideline_comparator.py**: Compare recommendations from different sources
  - Show alignment: "ICMR and WHO agree on..."
  - Show differences: "AHA recommends X, but CSI recommends Y because..."
  - Explain context: "Difference due to cost/availability in India"
- **alignment_analyzer.py**: Generate alignment reports
  - Which guidelines strongly agree?
  - Where do Indian guidelines diverge from global standards?
  - Why do they diverge? (cost, availability, population factors)

#### 7. **Validation**
Ensure quality:
- **guideline_validator.py**: 
  - Check completeness (recommendation, evidence grade, condition)
  - Detect forbidden interpretation (stick to what guideline says)
  - Ensure factual accuracy

### Entities (Already Exist in Ontology)

- `Guideline` ✅ (already defined)
- Predicate: `guideline_recommended_for` ✅ (Drug → Guideline)

**Need to Add:**
- `GuidelineRecommendation` (NEW) - specific recommendation within a guideline
- `IndiaContext` (NEW) - India-specific metadata (NLEM status, cost, availability)
- Predicates:
  - `supports_recommendation` (EvidenceStatement → GuidelineRecommendation)
  - `applies_to_condition` (Guideline → Condition)
  - `listed_in_nlem` (Drug → NLEM status)

### Data Flow

```
Phase 1 (Drugs) → RxCUI, Names, Brands
       ↓
Phase 2 (MOA) → Mechanisms, Targets, Pathways
       ↓
Phase 3 (Evidence) → Trials, Outcomes, Evidence Statements
       ↓
Phase 4 (Guidelines) → Guidelines + Evidence Links
       ↓
       ↓ (provides structured recommendations to:)
       ↓
    End User / Application Layer
```

## 🎯 Phase 4 Goals

1. **Extract Clinical Guidelines** from 2-3 authoritative sources
2. **Link Guidelines to Drugs** via `guideline_recommended_for` predicate
3. **Map Guidelines to Evidence** from Phase 3 (show supporting trials)
4. **Calculate Evidence Strength** (number of trials, sample sizes, consistency)
5. **Validate Consistency** between guideline recommendations and evidence

## 📋 Key Principles (Inherited from Phase 3)

1. **NO NEW RECOMMENDATIONS**: We extract existing guidelines, not create new ones
2. **TRANSPARENCY**: Show which trials support which guideline recommendations
3. **PROVENANCE**: Full citation for every guideline (source, year, URL)
4. **FACTUAL ONLY**: Link facts, don't interpret or editorialize

## 🚀 Suggested Data Sources

### 🇮🇳 Primary Sources - India-Specific (Tier 1)

1. **Indian Council of Medical Research (ICMR) Guidelines** ⭐
   - URL: https://main.icmr.nic.in/content/guidelines
   - Format: PDF primarily, some HTML
   - Coverage: Comprehensive, India-specific
   - Examples:
     - ICMR Guidelines on Hypertension
     - ICMR Diabetes Guidelines
     - ICMR COVID-19 Management Protocol
   - **Authority**: Government of India, highly authoritative

2. **National Health Portal (NHP) India**
   - URL: https://www.nhp.gov.in/
   - Format: Structured web content
   - Coverage: Disease guidelines, treatment protocols
   - **Authority**: Ministry of Health & Family Welfare, Government of India

3. **Drugs Controller General of India (DCGI) / CDSCO**
   - URL: https://cdsco.gov.in/
   - Format: PDF circulars, notifications
   - Coverage: Drug approvals, safety alerts, treatment guidelines
   - **Authority**: Regulatory body for pharmaceuticals

4. **Indian Pharmacopoeia Commission (IPC)**
   - URL: https://ipc.gov.in/
   - Format: Standards and guidelines
   - Coverage: Drug standards, quality guidelines

5. **Cardiological Society of India (CSI) Guidelines**
   - URL: https://www.csicon.org/
   - Format: PDF
   - Coverage: Cardiovascular diseases
   - Examples: CSI Guidelines on Hypertension, Heart Failure

6. **Research Society for Study of Diabetes in India (RSSDI)**
   - URL: https://www.rssdi.in/
   - Format: PDF guidelines
   - Coverage: Diabetes management specific to Indian population
   - **Important**: Addresses India-specific challenges (diet, genetics, resources)

7. **Indian Society of Critical Care Medicine (ISCCM)**
   - URL: https://www.isccm.org/
   - Coverage: ICU protocols, critical care guidelines

8. **National Programme for Prevention and Control of Cancer, Diabetes, CVD and Stroke (NPCDCS)**
   - URL: https://dghs.gov.in/content/1363_3_NationalProgrammePreventionControl.aspx
   - Coverage: National-level treatment protocols
   - **Authority**: Government of India

### 🌍 Global Sources (Tier 1)

9. **WHO Guidelines** ⭐
   - URL: https://www.who.int/publications/guidelines
   - Format: PDF, structured web content
   - Coverage: Global health standards, essential medicines
   - **Authority**: World Health Organization
   - **Relevance**: Referenced by Indian guidelines, global standard

10. **NICE (UK National Institute for Health and Care Excellence)** ⭐
    - URL: https://www.nice.org.uk/guidance
    - Format: HTML/PDF, some API access
    - Coverage: Comprehensive, evidence-based
    - **Authority**: UK government health body
    - **Relevance**: Evidence-based methodology, widely referenced

11. **American Heart Association / American College of Cardiology (AHA/ACC)**
    - URL: https://www.acc.org/guidelines
    - Format: PDF primarily
    - Coverage: Cardiovascular diseases
    - **Authority**: Leading US cardiovascular organizations
    - **Relevance**: Gold standard for cardiology

12. **American Diabetes Association (ADA) Standards of Care**
    - URL: https://diabetesjournals.org/care/issue
    - Format: PDF, structured
    - Coverage: Diabetes management
    - **Authority**: Leading diabetes organization
    - **Relevance**: Compare with RSSDI for India-specific adaptations

13. **European Society of Cardiology (ESC) Guidelines**
    - URL: https://www.escardio.org/Guidelines
    - Format: PDF
    - Coverage: Cardiovascular diseases
    - **Authority**: European cardiology standard

14. **Cochrane Library**
    - URL: https://www.cochranelibrary.com/
    - Format: Structured systematic reviews
    - Coverage: Evidence syntheses across all medical fields
    - **Relevance**: Supports guideline recommendations with systematic reviews

### 🇮🇳 India-Specific Context (Tier 2)

15. **Essential Medicines List India (National List of Essential Medicines - NLEM)** ⭐
    - URL: https://cdsco.gov.in/opencms/opencms/en/Drugs/National-List-of-Essential-Medicines/
    - Format: Structured list with therapeutic categories
    - **Critical for India**: Shows which drugs are actually available/affordable
    - **Latest**: NLEM 2022

16. **Indian Journal of Medical Research (IJMR)**
    - India-specific medical research and treatment insights
    
17. **National Medical Commission (NMC) Guidelines**
    - URL: https://www.nmc.org.in/
    - Medical education and practice guidelines

### 🌍 Global Context Sources

18. **WHO Model List of Essential Medicines**
    - URL: https://www.who.int/groups/expert-committee-on-selection-and-use-of-essential-medicines/essential-medicines-lists
    - Compare with NLEM for global vs India alignment

19. **UpToDate** (if licensed)
    - Evidence-based clinical decision support
    - Global perspective with local adaptations

20. **FDA Approved Drugs & Labels**
    - URL: https://www.fda.gov/drugs
    - Regulatory perspective from US
    - Compare approvals with CDSCO

### Key Advantages of Dual Coverage (India + Global):

✅ **Comprehensive Context**: See both Indian and international standards  
✅ **Comparison Capability**: Compare ICMR vs WHO vs AHA/ACC recommendations  
✅ **Evidence Validation**: Check if Indian guidelines align with global evidence  
✅ **Adaptation Insights**: Understand why Indian guidelines differ (cost, availability, population)  
✅ **Best Practices**: Learn from global leaders while respecting local context  
✅ **Gap Analysis**: Identify where Indian guidelines may need updates  
✅ **Resource Planning**: Show affordable alternatives when international standards aren't feasible  

### Implementation Strategy:

**Tier 1: Core Sources (Start Here)**
- 🇮🇳 ICMR Guidelines
- 🇮🇳 NLEM (Essential Medicines)
- 🌍 WHO Guidelines
- 🇮🇳 CSI (Cardiology) OR 🇮🇳 RSSDI (Diabetes)
- 🌍 NICE Guidelines

**Tier 2: Specialty Expansion**
- 🌍 AHA/ACC (Cardiology)
- 🌍 ADA (Diabetes)
- 🌍 ESC (European Cardiology)

**Tier 3: Evidence Support**
- 🌍 Cochrane Reviews
- 🌍 FDA/EMA regulatory data

## 🔍 Example Use Cases

### Use Case 1: Validate Guideline with Evidence (India-specific)
```python
from phase4_clinical_guidelines import get_guideline_with_evidence

guideline = get_guideline_with_evidence(
    guideline_id="ICMR_2020_HYPERTENSION",
    drug="metoprolol"
)

print(f"Guideline: {guideline.title}")
print(f"Source: {guideline.source} ({guideline.year})")
print(f"Recommendation: {guideline.recommendation_text}")
print(f"Supporting trials: {len(guideline.supporting_evidence)}")
print(f"NLEM Status: {guideline.india_context['nlem_status']}")
print(f"Avg Cost: {guideline.india_context['avg_cost_per_month']}")

for trial in guideline.supporting_evidence:
    print(f"  - {trial.nct_id}: {trial.outcome}")
```

### Use Case 2: Find Indian Guidelines for Drug
```python
from phase4_clinical_guidelines import find_guidelines_for_drug

guidelines = find_guidelines_for_drug("metoprolol", "6918", country="India")

for guideline in guidelines:
    print(f"{guideline.source} ({guideline.year}): {guideline.title}")
    print(f"  Evidence strength: {guideline.evidence_metrics['total_trials']} trials")
    print(f"  NLEM: {guideline.india_context['nlem_status']}")
    print(f"  Generic available: {guideline.india_context['generic_available']}")
```

### Use Case 3: Check Drug Availability in India
```python
from phase4_clinical_guidelines import check_india_availability

result = check_india_availability(drug_rxcui="6918")

print(f"Drug: {result.drug_name}")
print(f"NLEM Status: {result.nlem_status}")
print(f"Generic Available: {result.generic_available}")
print(f"Estimated Cost: {result.cost_range}")
print(f"Availability Score: {result.availability_score}")
print(f"Common Indian Brands: {', '.join(result.indian_brands)}")
```

### Use Case 4: Compare International vs Indian Guidelines
```python
from phase4_clinical_guidelines import compare_guidelines

comparison = compare_guidelines(
    drug_rxcui="6918",
    condition="Hypertension",
    sources=["ICMR", "WHO", "AHA/ACC"]
)

print("Guideline Comparison:")
for source, guideline in comparison.items():
    print(f"\n{source}:")
    print(f"  Recommendation: {guideline.recommendation}")
    print(f"  Evidence Level: {guideline.evidence_level}")
    if source == "ICMR":
        print(f"  India-specific: {guideline.india_notes}")
```

## ⚠️ Important Considerations

### Legal/Ethical
- **Copyright**: Guidelines may be copyrighted (check terms of use)
- **Attribution**: Must properly cite guideline sources
- **Medical Disclaimer**: This is for informational purposes, not clinical advice

### Technical Challenges
1. **PDF Parsing**: Most Indian guidelines are PDF-only (ICMR, CSI, RSSDI)
2. **Structure Extraction**: Guidelines lack uniform structure across organizations
3. **Version Management**: Guidelines update at different frequencies
4. **Drug Name Matching**: Guidelines use various naming conventions (generic vs brand)
5. **Evidence Mapping**: Linking Indian guidelines to global trials (Phase 3)
6. **Language**: Some regional guidelines may be in Hindi or other Indian languages
7. **Website Structure**: Different organizations have different website structures
8. **Access Control**: Some specialty society guidelines require membership
9. **NLEM Updates**: NLEM updated periodically, need version tracking

### Quality Control
1. **Source Verification**: Only use authoritative sources
2. **Update Frequency**: Guidelines should be recent (last 5 years preferred)
3. **Completeness**: Not all drugs have guidelines
4. **Specificity**: Some guidelines are very general

## 📊 Success Metrics

Phase 4 will be successful if:
1. ✅ Extract 50+ guidelines from 2-3 sources
2. ✅ Link 100+ drugs to relevant guidelines
3. ✅ Map 500+ Phase 3 trials to guideline recommendations
4. ✅ Calculate evidence strength for all guideline-drug pairs
5. ✅ All tests passing (unit + integration)
6. ✅ Full documentation and demos

## 🔄 Integration with Previous Phases

```
User Query: "What are the guidelines for metoprolol in hypertension? 
            Compare Indian and international recommendations."

Phase 1: Extract "metoprolol" → RxCUI 6918
         ↓
Phase 2: Get MOA → β1-blocker
         ↓
Phase 3: Get Evidence → 23 trials, -12.8 mmHg mean reduction
         ↓
Phase 4: Get Indian Guidelines → ICMR 2020, CSI Guidelines
         Get Global Guidelines → WHO, AHA/ACC 2017
         + NLEM Status → Essential Medicine (NLEM 2022)
         + Availability → Widely available as generic
         + Cost → ₹50-150/month
         ↓
         Show Comparison:
         
         🇮🇳 ICMR Recommendation (2020):
         "First-line for hypertension with CAD"
         Evidence: Class I, Level A
         India-specific: "Consider lower starting dose (25mg)"
         
         🇮🇳 CSI Guidelines (2019):
         "Preferred β-blocker for post-MI hypertension"
         Evidence: Strong recommendation
         
         🌍 WHO Essential Medicines (2021):
         "Listed as essential cardiovascular medicine"
         Global standard: Yes
         
         🌍 AHA/ACC Guidelines (2017):
         "First-line for hypertension with compelling indications"
         Evidence: Class I, Level A
         
         📊 Guideline Alignment:
         ✅ Strong agreement: All guidelines recommend as first-line
         ✅ Evidence level: Consistent (high quality evidence)
         📌 India-specific note: Lower starting dose due to body weight
         
         💊 India Context:
         - NLEM Status: Essential Medicine ✅
         - Generic available: Yes (multiple manufacturers)
         - Cost: ₹50-150/month (very affordable)
         - Common Indian brands: Metolar, Betaloc, Metolar-XR
         
         🔬 Supporting Evidence (Phase 3):
         "Supported by 23 RCTs with 5,420 participants"
         "Mean BP reduction: -12.8 mmHg (95% CI: -15.2 to -10.4)"
         "Consistent results across populations"
```

## 🤝 Decision Point

**Which option do you prefer?**

- **Option A**: Guideline extraction only (simpler, faster)
- **Option B**: Evidence synthesis only (no external APIs)
- **Option C**: Full integration (most comprehensive, more work)

I recommend **Option C** for maximum clinical utility, but we can start with **Option A** and add evidence linking later.

## 📝 Next Steps (If We Proceed)

1. **Choose primary data sources**:
   - ✅ ICMR Guidelines (government authority)
   - ✅ NLEM (National List of Essential Medicines)
   - ✅ One specialty society (CSI for cardiology OR RSSDI for diabetes)

2. **Build guideline extraction clients**:
   - PDF parser for ICMR guidelines
   - Web scraper for National Health Portal
   - NLEM structured data parser

3. **Extend ontology**:
   - Add `GuidelineRecommendation` entity
   - Add `IndiaContext` metadata structure
   - Add India-specific predicates

4. **Add India-specific enrichment**:
   - NLEM status lookup
   - Generic availability check
   - Cost estimation (if data available)
   - Common Indian brand names

5. **Evidence linking logic**:
   - Map ICMR guidelines to Phase 3 trials
   - Calculate evidence strength
   - Show consistency scores

6. **Write tests and demo**:
   - Unit tests for each client
   - Integration tests with all phases
   - Demo showing India-specific use cases

7. **Document everything**:
   - README with Indian sources
   - Examples with Indian drugs
   - India-specific considerations

**Your input needed:**
- Start with cardiovascular (CSI) or diabetes (RSSDI) guidelines?
- Should we include cost/pricing data for drugs in India?
- Any specific therapeutic areas of high priority?
- Do you have access to any Indian medical databases or subscriptions?
- Should we also track state-specific guidelines (some states have their own)?
