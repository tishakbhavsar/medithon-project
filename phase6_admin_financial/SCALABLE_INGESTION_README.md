# Scalable Reimbursement Ingestion Architecture

Complete framework for ingesting insurance coverage and pricing data from multiple sources.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│           Unified Reimbursement Service                     │
│  (Single Query Interface for All Sources)                   │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────▼────────┐ ┌────────▼────────┐ ┌───────▼────────┐
│   Government   │ │     Private     │ │    Pricing     │
│    Schemes     │ │    Insurance    │ │     Data       │
└───────┬────────┘ └────────┬────────┘ └───────┬────────┘
        │                   │                   │
  ┌─────┴─────┐      ┌──────┴──────┐     ┌─────┴─────┐
  │ CGHS      │      │ Star Health │     │ Jan       │
  │ PM-JAY    │      │ ICICI       │     │ Aushadhi  │
  │ ECHS      │      │ HDFC Ergo   │     │ NPPA      │
  │ ESI       │      │ Care Health │     │ MRP       │
  └───────────┘      └─────────────┘     └───────────┘
```

## Core Components

### 1. Base Classes (`base_insurance_pipeline.py`)

Abstract framework for any insurance source:

- **`BaseInsuranceDataSource`**: Abstract adapter for data sources
  - `FileBasedInsuranceDataSource`: CSV/JSON files
  - `APIBasedInsuranceDataSource`: REST APIs
  - `ScraperBasedInsuranceDataSource`: Web scrapers

- **`BaseInsurancePipeline`**: Abstract pipeline for plan creation
  - `ConfigurableInsurancePipeline`: Config-driven implementation

### 2. Concrete Implementations

#### Government Schemes
- **`nlem_ingestion.py`**: CGHS, PM-JAY, ECHS (NLEM-based)
- **`esi_ingestion.py`**: ESI (Employee State Insurance)

#### Private Insurance
- **`private_insurance_ingestion.py`**: Star Health, ICICI Lombard, HDFC Ergo, Care Health

#### Pricing Data
- **`nppa_scraper.py`**: NPPA ceiling prices scraper
- **`reimbursement_ingestion.py`**: Jan Aushadhi + MRP pricing

### 3. Unified Service (`unified_reimbursement_service.py`)

Single interface to query all sources:

```python
service = UnifiedReimbursementService()
service.load_all_plans()

# Query drug across all sources
result = service.check_drug_coverage('Metformin', patient_insurance='CGHS')

# Compare insurance plans
comparisons = service.compare_insurance_plans(['Metformin', 'Atorvastatin'])
```

## Quick Start

### Run Complete Demo

```bash
python demo_scalable_reimbursement.py
```

### Load Individual Sources

```python
# ESI only
from phase6_admin_financial.pipelines.esi_ingestion import run_esi_ingestion
pipeline, esi_plan = run_esi_ingestion()

# Private insurance only
from phase6_admin_financial.pipelines.private_insurance_ingestion import run_private_insurance_ingestion
plans, summary = run_private_insurance_ingestion()

# NPPA pricing only
from phase6_admin_financial.scrapers.nppa_scraper import scrape_nppa_to_file
data = scrape_nppa_to_file("output.csv")
```

## Data Sources

### Government Schemes (4 plans)

| Scheme | Coverage | Beneficiaries | Copay | Limit |
|--------|----------|---------------|-------|-------|
| **CGHS** | Central govt employees | 5M+ | 0% | Unlimited |
| **PM-JAY** | SECC eligible families | 100M+ | 0% | ₹5L/year |
| **ECHS** | Ex-servicemen | 6M+ | 0% | Unlimited |
| **ESI** | Workers <₹21k/month | 130M+ | 0% | Unlimited |

### Private Insurance (4+ plans)

| Insurer | Plan | Coverage | Copay | Premium/Year |
|---------|------|----------|-------|--------------|
| **Star Health** | Comprehensive | ₹10L | 10% | ₹12,000 |
| **ICICI Lombard** | Complete | ₹5L | 20% | ₹9,000 |
| **HDFC Ergo** | Optima Secure | ₹20L | 0% | ₹18,000 |
| **Care Health** | Supreme | ₹50L | 0% | ₹35,000 |

### Pricing Sources (3 types)

1. **MRP (Market Retail Price)**: Regular pharmacy prices
2. **Jan Aushadhi (PMBJP)**: Subsidized generic prices (~60% savings)
3. **NPPA Ceiling**: Maximum legal retail price (DPCO scheduled drugs)

## Adding New Sources

### Add New Government Scheme

```python
# Example: Railway Health Scheme
from phase6_admin_financial.pipelines.base_insurance_pipeline import (
    ConfigurableInsurancePipeline,
    FileBasedInsuranceDataSource
)

config = {
    'plan_id': 'RHS_2024',
    'plan_name': 'Railway Health Scheme',
    'plan_type': 'government',
    'coverage_tier': 'comprehensive',
    'copay_percentage': 0.0,
    'annual_limit_inr': None,  # Unlimited
}

data_source = FileBasedInsuranceDataSource('data/rhs_formulary.csv')
pipeline = ConfigurableInsurancePipeline(data_source, config)
plan = pipeline.load_and_create_plan()
```

### Add New Private Insurer

Just add to `PRIVATE_INSURANCE_CONFIGS` in `private_insurance_ingestion.py`:

```python
'max_bupa_reassure': {
    'plan_id': 'MAXBUPA_REASSURE_2024',
    'plan_name': 'Niva Bupa Reassure',
    'plan_type': 'private',
    'coverage_tier': 'comprehensive',
    'copay_percentage': 10.0,
    'annual_limit_inr': 3000000,
    'network_hospitals': 8000,
    'premium_estimate_inr_yearly': 15000,
}
```

### Add New Data Source Type

Extend `BaseInsuranceDataSource`:

```python
class DatabaseDataSource(BaseInsuranceDataSource):
    def __init__(self, db_connection_string):
        self.conn = connect(db_connection_string)
    
    def fetch_formulary(self):
        return self.conn.execute("SELECT * FROM formulary").fetchall()
    
    def get_source_metadata(self):
        return {'source_type': 'database'}
```

## Key Features

### 1. Configuration-Driven

Add new insurance plans via config files, no code changes:

```json
{
  "plan_id": "NEW_PLAN_2024",
  "plan_name": "New Insurance Plan",
  "plan_type": "private",
  "coverage_tier": "basic",
  "copay_percentage": 15.0,
  "annual_limit_inr": 300000
}
```

### 2. Multiple Data Adapters

- **File**: CSV, JSON, Excel
- **API**: REST APIs with auth
- **Scraper**: Selenium/BeautifulSoup
- **Database**: SQL/NoSQL (extend)

### 3. Unified Query Interface

Single service queries all sources simultaneously:

```python
result = service.check_drug_coverage('Metformin')

# Returns:
# - Coverage across 8+ insurance plans
# - Prices from 3 sources (MRP, Jan Aushadhi, NPPA)
# - Best option recommendation
# - Estimated out-of-pocket cost
```

### 4. Clinical Decision Support

```python
# Check patient's medication list against their insurance
comparisons = service.compare_insurance_plans([
    'Metformin',
    'Atorvastatin', 
    'Amlodipine'
])

# Shows:
# - Which plans cover all drugs
# - Lowest copay option
# - Premium costs
# - Out-of-pocket estimates
```

## File Structure

```
phase6_admin_financial/
├── pipelines/
│   ├── base_insurance_pipeline.py      # Abstract base classes
│   ├── nlem_ingestion.py               # CGHS, PM-JAY, ECHS
│   ├── esi_ingestion.py                # ESI scheme
│   ├── private_insurance_ingestion.py  # Private insurers
│   ├── reimbursement_ingestion.py      # Jan Aushadhi pricing
│   └── unified_reimbursement_service.py # Unified query service
├── scrapers/
│   └── nppa_scraper.py                 # NPPA ceiling prices
└── parsers/
    ├── nlem_parser.py                  # NLEM CSV parser
    └── jan_aushadhi_parser.py          # Jan Aushadhi parser

demo_scalable_reimbursement.py          # Complete demo
```

## API Examples

### Check Single Drug Coverage

```python
service = UnifiedReimbursementService()
service.load_all_plans()

result = service.check_drug_coverage('Metformin', patient_insurance='CGHS')

print(f"Covered by CGHS: {result.government_coverage['CGHS']}")
print(f"MRP: Rs.{result.mrp_price}")
print(f"Jan Aushadhi: Rs.{result.jan_aushadhi_price}")
print(f"Savings: Rs.{result.mrp_price - result.jan_aushadhi_price}")
```

### Compare Insurance Plans

```python
patient_drugs = ['Metformin', 'Atorvastatin', 'Amlodipine']
comparisons = service.compare_insurance_plans(patient_drugs)

for plan_name, data in comparisons.items():
    print(f"{plan_name}: {data['coverage_percentage']}% coverage")
```

### Get Statistics

```python
stats = service.get_summary_statistics()

print(f"Total Plans: {stats['total_plans']}")
print(f"Drugs with Pricing: {stats['drugs_with_mrp']}")
```

## Performance

- **Load Time**: ~30 seconds (all sources)
- **Query Time**: <100ms per drug
- **Memory**: ~50MB (8 plans + 50 drugs)

## Scaling Considerations

### Current Capacity
- ✅ 8 insurance plans
- ✅ 50+ drugs with pricing
- ✅ 4 data source types

### Scale to 100+ Plans
1. Use database instead of in-memory dicts
2. Add caching layer (Redis)
3. Lazy loading of formularies
4. Batch query optimization

### Scale to 1000+ Drugs
1. Index drug names (Elasticsearch)
2. Pre-compute coverage matrices
3. Use async queries
4. Implement pagination

## Integration Points

### Knowledge Graph
```python
# Add insurance coverage as drug properties
drug_node = graph.get_drug('Metformin')
drug_node.insurance_coverage = result.government_coverage
drug_node.pricing = {
    'mrp': result.mrp_price,
    'jan_aushadhi': result.jan_aushadhi_price
}
```

### Clinical Workflows
```python
# At prescription time
drug = 'Metformin'
patient_insurance = 'CGHS'

result = service.check_drug_coverage(drug, patient_insurance)

if result.government_coverage[patient_insurance]:
    show_alert("Covered by patient's insurance")
    show_pricing_options(result)
```

## Testing

```bash
# Test ESI ingestion
python phase6_admin_financial/pipelines/esi_ingestion.py

# Test private insurance
python phase6_admin_financial/pipelines/private_insurance_ingestion.py

# Test NPPA scraper
python phase6_admin_financial/scrapers/nppa_scraper.py

# Test unified service
python phase6_admin_financial/pipelines/unified_reimbursement_service.py

# Full integration test
python demo_scalable_reimbursement.py
```

## Next Steps

1. **Add More Sources**
   - State government schemes (Maharashtra MAJES, Karnataka Arogya)
   - More private insurers (Bajaj Allianz, Reliance)
   - Corporate group policies

2. **Real Data Integration**
   - Scrape actual NPPA Excel files
   - Integrate with CGHS/ESI APIs (if available)
   - Partner with private insurers for live formularies

3. **Advanced Features**
   - Pre-authorization workflow
   - Claim status tracking
   - Network hospital finder
   - Alternative drug suggestions

4. **Production Readiness**
   - Database backend
   - Caching layer
   - API endpoints
   - Admin dashboard

## License

Part of MediThon26 project.
