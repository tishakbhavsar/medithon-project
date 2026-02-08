# Phase 3: Evidence & Trials Layer

**Purpose**: Ingest clinical trial data and evidence from authoritative sources with ZERO interpretations.

## 🎯 Core Principle

**ONLY FACTS. NO INTERPRETATIONS.**

Phase 3 stores objective measurements from clinical trials and published research. It does NOT make conclusions, comparisons, or recommendations.

## 📚 Data Sources

1. **ClinicalTrials.gov API v2**
   - Clinical trial metadata (NCT IDs, phases, conditions)
   - Trial outcomes (endpoints, p-values, measurements)
   - Sponsor information

2. **PubMed Entrez API**
   - Randomized Controlled Trials (RCTs)
   - Meta-analyses
   - Publication metadata (PMIDs, authors, journals)

## 🚫 Forbidden Content

Phase 3 **NEVER** includes:
- ❌ "Drug A is better than Drug B"
- ❌ "Preferred treatment"
- ❌ "Superior efficacy"
- ❌ "First-line therapy"
- ❌ Any rankings or recommendations

## ✅ Allowed Content

Phase 3 **ONLY** includes:
- ✅ P-values (e.g., "p=0.023")
- ✅ Endpoints (e.g., "Mean reduction in systolic BP")
- ✅ Measured values (e.g., "-12.4 mmHg")
- ✅ Confidence intervals (e.g., "95% CI: -15.2 to -9.6")
- ✅ Sample sizes (e.g., "n=240")

## 🏗️ Architecture

### Components

```
phase3_evidence_trials/
├── __init__.py                      # Module exports
├── clinicaltrials_client.py         # ClinicalTrials.gov API v2
├── pubmed_client.py                 # PubMed Entrez API
├── trials_ingestion_service.py     # Orchestration layer
├── demo_phase3_evidence.py          # Demonstration script
├── test_phase3.py                   # Unit tests
└── README.md                        # This file
```

### Entities

Defined in `ontology/entities.py`:

1. **ClinicalTrial**
   - `nct_id`: NCT identifier
   - `title`: Trial title
   - `phase`: Trial phase (e.g., "Phase 3")
   - `status`: Trial status
   - `population`: Eligibility criteria
   - `condition`: Medical condition
   - `start_date`: Start date
   - `completion_date`: Completion date
   - `sponsor`: Sponsoring organization

2. **TrialOutcome**
   - `outcome_id`: Unique identifier
   - `trial_nct_id`: Parent trial NCT ID
   - `endpoint`: Outcome measure (e.g., "Systolic BP")
   - `value`: Measured value
   - `p_value`: Statistical significance
   - `confidence_interval`: Confidence interval
   - `sample_size`: Sample size
   - `arm_name`: Trial arm name

3. **EvidenceStatement**
   - `statement_id`: Unique identifier
   - `subject_id`: Drug RxCUI
   - `predicate`: Relationship type (e.g., "studied_in")
   - `object_id`: Trial NCT ID or PMID
   - `source`: "ClinicalTrials.gov" or "PubMed"
   - `source_type`: "rct" or "meta_analysis"
   - `source_id`: NCT ID or PMID
   - `description`: Factual description
   - `evidence_level`: "high", "medium", or "low"

### Predicates

Defined in `ontology/predicates.py`:

- `used_in`: Brand → ClinicalTrial
- `has_outcome`: ClinicalTrial → TrialOutcome
- `based_on`: EvidenceStatement → ClinicalTrial
- `comparator_drug`: ClinicalTrial → DrugMolecule

## 🚀 Usage

### Basic Ingestion

```python
from phase3_evidence_trials import ingest_drug

# Ingest all trial data for a drug
result = ingest_drug(
    drug_name="metoprolol",
    drug_rxcui="6918",
    max_trials=50
)

print(f"Found {len(result.trials)} trials")
print(f"Found {len(result.outcomes)} outcomes")
print(f"Found {len(result.evidence_statements)} evidence statements")
```

### Advanced Ingestion

```python
from phase3_evidence_trials import TrialsIngestionService

service = TrialsIngestionService()

result = service.ingest_drug_trials(
    drug_name="atenolol",
    drug_rxcui="1202",
    max_trials=20,
    max_rcts=10,
    max_meta_analyses=5,
    include_outcomes=True
)

# Show summary statistics
summary = result.summary()
print(summary)
```

### Specific Trial

```python
from phase3_evidence_trials import ingest_trial

# Fetch a specific trial by NCT ID
trial = ingest_trial("NCT02727855")

if trial:
    print(f"Trial: {trial.title}")
    print(f"Phase: {trial.phase}")
    print(f"Status: {trial.status}")
    
    # Outcomes are attached to metadata
    for outcome in trial.metadata.get('outcomes', []):
        print(f"  {outcome['endpoint']}: {outcome['value']}")
```

### ClinicalTrials.gov API

```python
from phase3_evidence_trials import ClinicalTrialsClient

client = ClinicalTrialsClient()

# Search for trials
trials = client.search_by_drug("metoprolol", max_results=10)

for trial in trials:
    print(f"{trial.nct_id}: {trial.title}")
    
    # Get full details
    details = client.get_trial_details(trial.nct_id)
    
    # Extract outcomes
    outcomes = client.extract_outcomes(trial.nct_id)
    for outcome in outcomes:
        print(f"  {outcome.endpoint}: {outcome.value}")
```

### PubMed API

```python
from phase3_evidence_trials import PubMedClient

client = PubMedClient()

# Search for RCTs
pmids = client.search_rcts("metoprolol", "hypertension", max_results=10)

for pmid in pmids:
    article = client.fetch_article_details(pmid)
    print(f"{pmid}: {article.title}")
    print(f"  Authors: {', '.join(article.authors)}")
    print(f"  Journal: {article.journal}")

# Search for meta-analyses
meta_pmids = client.search_meta_analyses("metoprolol", max_results=5)
```

## 🧪 Testing

Run unit tests:

```bash
python phase3_evidence_trials/test_phase3.py
```

Run demo:

```bash
python phase3_evidence_trials/demo_phase3_evidence.py
```

## 📊 Example Output

### Trial Data

```
NCT02727855: Efficacy of Metoprolol in Hypertension
Phase: Phase 3
Status: COMPLETED
Condition: Hypertension
Population: Adults 18-75 with Stage 2 hypertension

Outcomes:
  - Mean reduction in systolic BP: -12.4 mmHg (p=0.023, 95% CI: -15.2 to -9.6)
  - Mean reduction in diastolic BP: -8.1 mmHg (p=0.012, 95% CI: -10.3 to -5.9)
  - Adverse events: 15.2% (n=18/120)
```

### Evidence Statements

```
PMID: 12345678
Source Type: rct
Title: Randomized controlled trial of metoprolol vs placebo in hypertension
Authors: Smith J, Jones A, Brown K
Journal: New England Journal of Medicine
Publication Date: 2023-01
Evidence Level: high
```

## ⚠️ Rate Limits

### ClinicalTrials.gov
- **Limit**: 1000 requests/day
- **Implementation**: 1.0 second delay between requests

### PubMed
- **Without API Key**: 3 requests/second
- **With API Key**: 10 requests/second
- **Implementation**: 0.34 second delay (no key) or 0.1 second (with key)

Get an NCBI API key: https://www.ncbi.nlm.nih.gov/account/

```python
# Use API key for higher limits
client = PubMedClient(api_key="your_api_key_here")
```

## 🔍 Validation

Phase 3 includes a validation function to ensure no interpretations:

```python
from phase3_evidence_trials import TrialsIngestionService

service = TrialsIngestionService()
result = service.ingest_drug_trials("metoprolol", "6918")

# Validate no interpretations
violations = service.validate_no_interpretations(result)

if sum(len(v) for v in violations.values()) == 0:
    print("✅ PASSED: No interpretation violations")
else:
    print("❌ FAILED: Found violations")
    for entity_type, violation_list in violations.items():
        for v in violation_list:
            print(f"  {v}")
```

## 🔗 Integration with Other Phases

### Phase 1: Drug Extraction
Phase 3 uses RxCUIs from Phase 1 to link trials to drugs.

### Phase 2: MOA Ingestion
Phase 3 can link trial outcomes to mechanisms of action.

### Phase 4: Guideline Layer (Future)
Phase 4 will use Phase 3 evidence to support guideline recommendations.

## 📝 Notes

1. **API Keys**: No API keys required for basic functionality
2. **Rate Limiting**: Automatically enforced to comply with API limits
3. **Error Handling**: Gracefully handles API failures and missing data
4. **Caching**: No built-in caching (implement if needed for production)

## 🐛 Troubleshooting

### "Too many requests" error
- Increase `rate_limit_delay` parameter
- Use an NCBI API key for PubMed

### Empty results
- Check drug name spelling
- Try alternative drug names (brand vs generic)
- Check if trials exist on ClinicalTrials.gov website

### Parsing errors
- Some trials may have incomplete data
- The client handles missing fields gracefully
- Check trial NCT ID directly on website if issues persist

## 📚 References

- [ClinicalTrials.gov API v2 Documentation](https://clinicaltrials.gov/data-api/api)
- [PubMed Entrez API Documentation](https://www.ncbi.nlm.nih.gov/books/NBK25501/)
- [ClinicalTrials.gov Website](https://clinicaltrials.gov/)
- [PubMed Website](https://pubmed.ncbi.nlm.nih.gov/)
