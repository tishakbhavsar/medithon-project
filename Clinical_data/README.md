# OpenFDA Clinical Data Extractor

Python module for retrieving drug Mechanism of Action (MOA) and other clinical data from the openFDA API.

## Features

- Extract Mechanism of Action from FDA drug labels
- Search by brand name, generic name, or NDC code
- Automatic text cleaning and formatting
- Caching for improved performance
- Access to complete FDA label data

## Installation

```bash
pip install requests
```

## Quick Start

### Command Line

```bash
python openfda_moa_extractor.py Humira
python openfda_moa_extractor.py Keytruda
python openfda_moa_extractor.py Lipitor
```

### Python Code

```python
from Clinical_data.openfda_moa_extractor import get_drug_moa

# Simple lookup
moa = get_drug_moa("Humira")

if moa:
    print(f"Drug: {moa.brand_name}")
    print(f"Generic: {moa.generic_name}")
    print(f"MOA: {moa.moa_text}")
```

### Integration with Drug Extraction

```python
from drug_extraction import DrugExtractor
from Clinical_data.openfda_moa_extractor import OpenFDAMOAExtractor

# Extract drug from query
extractor = DrugExtractor()
query = "What is the MOA for Humira?"
drugs = extractor.extract_from_text(query)

# Get MOA
moa_extractor = OpenFDAMOAExtractor()
moa = moa_extractor.get_moa(drugs[0].normalized_name)

print(moa.moa_text)
```

## API Rate Limits

**Without API Key:**
- 40 requests per minute
- 1,000 requests per day

**With API Key (Free):**
- 240 requests per minute
- 120,000 requests per day

Get a free API key at: https://open.fda.gov/apis/authentication/

```python
extractor = OpenFDAMOAExtractor(api_key="YOUR_API_KEY")
```

## Available Methods

### `get_moa(drug_name: str)`
Retrieve MOA by drug name (brand or generic).

### `get_moa_by_ndc(ndc_code: str)`
Retrieve MOA using National Drug Code.

### `get_full_label(drug_name: str)`
Get complete FDA label with all sections.

### `get_available_sections(drug_name: str)`
List all available sections in a drug's label.

### `search_multiple_drugs(drug_names: List[str])`
Batch retrieval for multiple drugs.

## Complete Integration Demo

```bash
cd Clinical_data
python demo_clinical_integration.py
```

This demonstrates:
1. Query → Drug extraction → RxNorm normalization → MOA retrieval
2. Brand vs Generic name searches
3. Available label sections

## Example Output

```
Query: "What is the MOA for Humira?"

[Step 1] Extracting drug name...
  ✓ Detected: Humira

[Step 2] Normalizing via RxNorm...
  ✓ RxCUI: 331266
    Brand: Humira
    Generic: Adalimumab

[Step 3] Retrieving MOA from openFDA...
  ✓ Found MOA for: Humira
  
  Mechanism of Action:
  ────────────────────────────────────────────────────────────
  Adalimumab is a recombinant human IgG1 monoclonal antibody
  specific for human tumor necrosis factor (TNF). Adalimumab
  binds specifically to TNF-alpha and blocks its interaction
  with the p55 and p75 cell surface TNF receptors...
  ────────────────────────────────────────────────────────────
```

## Other Available Label Sections

The openFDA API provides access to many label sections:
- `indications_and_usage`
- `dosage_and_administration`
- `contraindications`
- `warnings_and_cautions`
- `adverse_reactions`
- `drug_interactions`
- `use_in_specific_populations`
- `clinical_pharmacology`
- `pharmacokinetics`
- `clinical_studies`

## Error Handling

The module gracefully handles:
- Drug not found in openFDA
- No MOA section in label
- API timeouts and rate limits
- Network errors

## Notes

- Not all drugs have MOA sections in their FDA labels
- Very new drugs may not be in openFDA yet
- Some generic drugs may not have separate labels
- Labels are updated periodically by FDA

## Integration Points

This module is designed to work seamlessly with:
1. **Drug Extraction Pipeline** - Receives normalized drug names
2. **RxNorm Client** - Uses RxCUI for precise matching
3. **Reimbursement Pipeline** - Provides clinical context for coverage decisions

## API Documentation

Official openFDA documentation: https://open.fda.gov/apis/drug/label/
