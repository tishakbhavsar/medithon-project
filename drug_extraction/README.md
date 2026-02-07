# Drug Extraction Pipeline

A robust three-tier drug name extraction system for building a "digital medical representative." This pipeline handles the critical first step of extracting, correcting, and normalizing drug names from HCP queries.

## 🎯 Architecture

### **Tier 1: Neural Extraction (The "Hunter")**
- Uses **scispaCy** models pre-trained on biomedical text
- Recognizes drug entities from context, even unfamiliar names
- Handles brand names, generics, and biologics

### **Tier 2: Fuzzy Matching (The "Corrector")**
- Corrects misspellings using RapidFuzz (Levenshtein distance)
- Validates against known drug dictionary
- Handles complex biologic names with typos

### **Tier 3: Knowledge Graph Mapping (The "Anchor")**
- Normalizes to RxNorm standard identifiers (RxCUI)
- Maps brand ↔ generic relationships
- Retrieves NDC codes for billing/reimbursement

## 📦 Installation

```bash
# Install dependencies
cd drug_extraction
pip install -r requirements.txt

# Install scispaCy model (choose based on your needs)
# Small model (faster, less accurate):
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_core_sci_sm-0.5.1.tar.gz

# Medium model (balanced):
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_core_sci_md-0.5.1.tar.gz

# Large model (best accuracy):
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_core_sci_lg-0.5.1.tar.gz
```

## 🚀 Quick Start

### Basic Extraction

```python
from drug_extraction import extract_drugs

# Simple extraction
query = "What is the MOA for Orencia IV?"
drugs = extract_drugs(query)

for drug in drugs:
    print(f"Found: {drug.normalized_name}")
    print(f"Formulation: {drug.formulation_hint}")
```

### Complete Pipeline with RxNorm

```python
from drug_extraction import DrugExtractor, RxNormClient

# Initialize
extractor = DrugExtractor()
rxnorm_client = RxNormClient()

# Extract from query
query = "Patient starting on Humira for RA"
mentions = extractor.extract_from_text(query)

# Normalize to RxNorm
for mention in mentions:
    normalized = rxnorm_client.normalize_drug(mention.normalized_name)
    print(f"RxCUI: {normalized.rxcui}")
    print(f"Generic: {normalized.generic_name}")
    print(f"Brand: {normalized.brand_name}")
```

### Batch Processing

```python
queries = [
    "What's the coverage for Humira?",
    "Keytruda vs Opdivo comparison",
    "Dupixent prior auth requirements"
]

all_mentions = extractor.batch_extract(queries)
```

## 📊 Structured Output Schema

Each extracted drug produces a structured record:

```python
{
    "raw_mention": "Orencia IV",
    "normalized_name": "Abatacept",
    "rxcui": "831533",
    "formulation_hint": "IV",
    "brand_status": "Brand",
    "generic_name": "Abatacept",
    "brand_name": "Orencia",
    "ingredients": ["Abatacept"]
}
```

This structured output can trigger downstream pipelines:
- **Clinical Pipeline**: MOA, dosing, contraindications
- **Financial Pipeline**: Reimbursement, prior auth
- **Regulatory Pipeline**: FDA status, warnings

## 🧪 Running Examples

```bash
python drug_extraction/demo_extraction.py
```

This will run 6 comprehensive examples:
1. Basic extraction
2. Fuzzy correction (misspellings)
3. Complete three-tier pipeline
4. Batch processing
5. Formulation detection (Part B vs D)
6. Structured output for integration

## 🏗️ Use Cases

### Medicare Part B vs Part D Classification
```python
query = "Remicade IV infusion in clinic"
mentions = extractor.extract_from_text(query)

if mentions[0].formulation_hint == "IV":
    coverage = "Part B (Medical Benefit)"
```

### Prior Authorization Routing
```python
normalized = rxnorm_client.normalize_drug("Humira")
ndc_codes = rxnorm_client.get_ndc_codes(normalized.rxcui)
# Use NDC codes to query reimbursement database
```

### Drug-Drug Interaction Checking
```python
rxcuis = ["207106", "226716"]  # Metformin, Atorvastatin
interactions = rxnorm_client.find_interactions(rxcuis)
```

## 🔧 API Reference

### DrugExtractor

**Methods:**
- `extract_from_text(text: str)` → Extract drugs from single text
- `batch_extract(texts: List[str])` → Process multiple texts efficiently
- `add_to_dictionary(drug_names: List[str])` → Extend known drug list

**Parameters:**
- `model_name`: scispaCy model ("en_core_sci_sm", "md", "lg")
- `fuzzy_threshold`: Minimum match score (0-100, default: 85)

### RxNormClient

**Methods:**
- `normalize_drug(raw_mention: str)` → Complete normalization
- `get_rxcui(drug_name: str)` → Get RxCUI for exact match
- `approximate_match(term: str)` → Fuzzy search in RxNorm
- `get_ndc_codes(rxcui: str)` → Retrieve NDC codes
- `find_interactions(rxcui_list: List[str])` → Check drug interactions

## 📈 Performance Considerations

- **Caching**: RxNorm API calls are cached with `@lru_cache` (1000 entries)
- **Batch Processing**: Use `batch_extract()` for multiple queries (leverages spaCy pipes)
- **API Rate Limiting**: Built-in 0.1s delay between RxNorm calls
- **Model Size**: 
  - Small (13MB): ~50ms per query
  - Medium (42MB): ~100ms per query
  - Large (168MB): ~200ms per query

## 🛠️ Integration with Existing Pipeline

This extraction module is designed to be the **first stage** in your medical representative pipeline:

```
User Query
    ↓
[Drug Extraction] ← You are here
    ↓
Intent Classification (Clinical vs Financial)
    ↓
Database Routing
    ↓
Response Generation
```

### Example Integration

```python
# Step 1: Extract drug
from drug_extraction import DrugExtractor, RxNormClient

extractor = DrugExtractor()
rxnorm = RxNormClient()

query = "What's the reimbursement for Orencia?"
drugs = extractor.extract_from_text(query)

if not drugs:
    print("No drug mentioned - route to general FAQ")
    exit()

# Step 2: Normalize
normalized = rxnorm.normalize_drug(drugs[0].normalized_name)

# Step 3: Route to appropriate pipeline
if "reimbursement" in query.lower():
    # Import your reimbursement pipeline
    from ReimbursmentInfoPipeline import query_coverage
    result = query_coverage(normalized.rxcui)
elif "moa" in query.lower() or "mechanism" in query.lower():
    # Import your clinical pipeline
    from Clinical_data import query_mechanism
    result = query_mechanism(normalized.rxcui)
```

## 🐛 Troubleshooting

**Issue**: "Model 'en_core_sci_sm' not found"
```bash
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_core_sci_sm-0.5.1.tar.gz
```

**Issue**: No drugs detected
- The scispaCy model may not recognize very new drugs
- Add them manually: `extractor.add_to_dictionary(["NewDrugName"])`

**Issue**: RxNorm API timeout
- Check your internet connection
- RxNav may be experiencing downtime (rare)
- The client has automatic retry logic (3 attempts)

## 📚 References

- [scispaCy Documentation](https://allenai.github.io/scispacy/)
- [RxNav API Documentation](https://rxnav.nlm.nih.gov/RxNormAPIs.html)
- [RxNorm Overview](https://www.nlm.nih.gov/research/umls/rxnorm/)

## 📝 License

MIT License - Feel free to use in your medical representative system.

## 🤝 Contributing

This is a production-ready foundation. Consider extending with:
- [ ] BioBERT integration for even better accuracy
- [ ] Dosage extraction (e.g., "40mg" from "Humira 40mg")
- [ ] Negation detection ("patient NOT on Humira")
- [ ] Temporal extraction ("started Humira 3 months ago")
