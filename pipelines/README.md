# Data Pipelines for Real Data Ingestion

This directory contains data ingestion pipelines to fetch real data from various Indian government sources and international organizations like WHO.

## Overview

The pipelines transition the system from **sample data** (used in development) to **production-ready real data** from official sources.

## Pipeline Architecture

```
Master Pipeline Orchestrator
│
├── Phase 4 Pipelines (Clinical Guidelines)
│   ├── NLEM Real Ingester → 400+ essential medicines from MoHFW
│   ├── Jan Aushadhi Scraper → 1,500+ generic medicine prices
│   └── WHO Guidelines Downloader → 10+ key WHO guidelines
│
└── Phase 5 Pipelines (Regulatory Anchoring)
    └── CDSCO Scraper → 10,000+ approved drugs from India's FDA
```

## Pipeline Components

### 1. **Master Pipeline** (`master_pipeline.py`)
Orchestrates all data ingestion stages.

**Usage:**
```bash
# Run all pipelines
python pipelines/master_pipeline.py --phases all

# Run specific phases
python pipelines/master_pipeline.py --phases phase4 phase5

# Validate data only (no ingestion)
python pipelines/master_pipeline.py --validate-only
```

**Features:**
- Centralized logging
- Error handling and recovery
- Data validation framework
- Pipeline execution reports
- Progress tracking

---

### 2. **NLEM Real Ingester** (`nlem_real_ingester.py`)
Downloads and parses **National List of Essential Medicines (NLEM) 2022**.

**Data Source:** Ministry of Health & Family Welfare (MoHFW)
- URL: https://main.mohfw.gov.in/sites/default/files/NLEM%2C%202022.xlsx
- Format: Excel or PDF
- Expected: 400+ essential medicines

**What it does:**
1. Downloads NLEM 2022 from MoHFW website
2. Parses Excel (pandas) or PDF (pdfplumber)
3. Extracts: INN name, category, dosage forms, strengths
4. Maps INN → RxCUI via RxNorm API
5. Creates `IndiaContext` entities (Phase 4a)
6. Saves to: `data/ingested/nlem_2022.json`

**Usage:**
```python
from pipelines.nlem_real_ingester import NLEMRealIngester

ingester = NLEMRealIngester()
nlem_file = ingester.download_nlem_2022()
drugs = ingester.parse_nlem_file(nlem_file)
contexts = ingester.create_india_contexts(drugs)
ingester.save_contexts(contexts, 'data/ingested/nlem_2022.json')
```

---

### 3. **Jan Aushadhi Price Scraper** (`jan_aushadhi_scraper.py`)
Scrapes real generic medicine prices from **Pradhan Mantri Bhartiya Janaushadhi Kendras**.

**Data Source:** Jan Aushadhi
- Website: https://janaushadhi.gov.in/
- Expected: 1,500+ generic medicines with MRP

**What it does:**
1. Scrapes product catalog from janaushadhi.gov.in (OR loads from CSV)
2. Extracts: drug name, strength, pack size, MRP, Jan Aushadhi price
3. Creates `DrugPrice` entities (Phase 4c)
4. Saves to: `data/ingested/jan_aushadhi_prices.json`

**Important Notes:**
- ⚠️ Web scraping must respect robots.txt and rate limits
- Prefer CSV method if official data download available
- Contact Jan Aushadhi helpdesk for bulk data access

**Usage (CSV method - recommended):**
```python
from pipelines.jan_aushadhi_scraper import JanAushadhiScraper

scraper = JanAushadhiScraper()
products = scraper.load_from_csv('data/raw/jan_aushadhi_pricelist.csv')
prices = scraper.create_price_entities(products)
scraper.save_prices(prices, 'data/ingested/jan_aushadhi_prices.json')
```

**Usage (Web scraping):**
```python
products = scraper.scrape_product_catalog(max_products=100)
prices = scraper.create_price_entities(products)
scraper.save_prices(prices, 'data/ingested/jan_aushadhi_prices.json')
```

---

### 4. **WHO Guidelines Downloader** (`who_guidelines_downloader.py`)
Downloads and parses **WHO clinical guideline PDFs**.

**Data Source:** World Health Organization (WHO)
- WHO Publications: https://www.who.int/publications/
- Expected: 10+ key guidelines (Hypertension, Diabetes, Essential Medicines List, etc.)

**WHO Guidelines Catalog:**
1. WHO Guidelines for Management of Hypertension (2021)
2. WHO Guidelines for Management of Type 2 Diabetes (2020)
3. WHO Model List of Essential Medicines (EML) (2023)
4. WHO Guidelines for Treatment of Tuberculosis (2022)
5. WHO Guidelines for Malaria Treatment (2021)
6. WHO Guidelines for HIV Treatment (2021)
7. WHO Guidelines for Management of Asthma (2020)
8. WHO Guidelines for COPD (2021)
9. WHO Guidelines for Mental Health (2022)
10. WHO Guidelines for CVD Prevention (2020)

**What it does:**
1. Downloads WHO guideline PDFs from publication pages
2. Extracts text using Phase 4b PDF parser (pdfplumber)
3. Identifies recommendation sections by keywords
4. Extracts drug recommendations
5. Creates `Guideline` and `GuidelineRecommendation` entities (Phase 4c)
6. Saves to: `data/ingested/who_guidelines.json`

**Usage:**
```python
from pipelines.who_guidelines_downloader import WHOGuidelinesDownloader

downloader = WHOGuidelinesDownloader()
downloaded = downloader.download_all_guidelines()

# Parse each guideline
guidelines = []
for guideline_pdf in downloaded:
    guideline = downloader.parse_guideline(guideline_pdf)
    if guideline:
        guidelines.append(guideline)

downloader.save_guidelines(guidelines, 'data/ingested/who_guidelines.json')
```

**Parsing Challenges:**
- WHO PDFs have complex layouts (tables, figures, multi-column text)
- Recommendations span multiple pages
- Need to extract: strength of recommendation, quality of evidence
- Drug names need mapping to RxCUI

---

### 5. **CDSCO Approval Scraper** (`cdsco_scraper.py`)
Scrapes drug approval data from **Central Drugs Standard Control Organization (CDSCO)** - India's FDA.

**Data Source:** CDSCO
- Website: https://cdsco.gov.in/
- Expected: 10,000+ approved drugs

**CDSCO Databases:**
1. Approved Drugs: https://cdsco.gov.in/opencms/opencms/en/Drugs/Approved-Drugs/
2. Banned Drugs: https://cdsco.gov.in/opencms/opencms/en/Drugs/Banned-Drugs/
3. Restricted Drugs: https://cdsco.gov.in/opencms/opencms/en/Drugs/Restricted-Drugs/
4. Schedule Drugs (H, H1, X): https://cdsco.gov.in/opencms/opencms/en/Drugs/Drugs-Control/

**What it does:**
1. Scrapes CDSCO drug approval database (OR loads from CSV)
2. Extracts: approval status, date, indications, schedule classification
3. Maps drug names to RxCUI via RxNorm API
4. Creates `Approval` entities (Phase 5)
5. Saves to: `data/ingested/cdsco_approvals.json`

**Important Notes:**
- ⚠️ CDSCO data may be in PDF/Excel files (not HTML tables)
- May need to manually download and convert to CSV
- Consider contacting CDSCO for bulk data access: dcgi.cdsco@gov.in

**Usage (CSV method - recommended):**
```python
from pipelines.cdsco_scraper import CDSCOScraper
from drug_extraction.rxnorm_client import RxNormClient

scraper = CDSCOScraper()
rxnorm = RxNormClient()

# Load from CSV
approvals = scraper.load_from_csv('data/raw/cdsco_approved_drugs.csv')

# Map drug names to RxCUI
rxcui_map = {}
for record in approvals:
    rxcui = rxnorm.get_rxcui_by_name(record.generic_name)
    if rxcui:
        rxcui_map[record.generic_name] = rxcui

# Create Approval entities
approval_entities = scraper.create_approval_entities(approvals, rxcui_map)
scraper.save_approvals(approval_entities, 'data/ingested/cdsco_approvals.json')
```

---

## Data Flow

```
Government Sources → Scrapers/Ingesters → Entity Creation → JSON Storage → Graph Database

1. MoHFW (NLEM)          → nlem_real_ingester     → IndiaContext      → nlem_2022.json
2. Jan Aushadhi         → jan_aushadhi_scraper   → DrugPrice        → jan_aushadhi_prices.json
3. WHO Publications     → who_guidelines_dl      → Guideline        → who_guidelines.json
4. CDSCO               → cdsco_scraper          → Approval         → cdsco_approvals.json
```

## Output Files

All ingested data is saved to `data/ingested/`:

```
data/ingested/
├── nlem_2022.json              # 400+ essential medicines (IndiaContext)
├── jan_aushadhi_prices.json    # 1,500+ generic prices (DrugPrice)
├── who_guidelines.json         # 10+ WHO guidelines (Guideline)
└── cdsco_approvals.json        # 10,000+ approvals (Approval)
```

## Dependencies

```bash
# Core dependencies
pip install requests beautifulsoup4 pandas pdfplumber

# For drug name standardization
# (RxNorm client already exists in drug_extraction/)

# For Phase 4b PDF parsing
# (PDF parser already exists in phase4_clinical_guidelines/parsers/)
```

## Data Validation

The master pipeline includes validation checks:

1. **Entity Count Validation**: Compare against expected counts
2. **RxCUI Mapping Success Rate**: Should be >80%
3. **Required Fields**: Check all mandatory fields present
4. **Data Completeness**: Verify no empty/null critical fields
5. **Duplicate Detection**: Check for duplicate entities

Run validation:
```bash
python pipelines/master_pipeline.py --validate-only
```

## Important Considerations

### Web Scraping Ethics
- ✅ Always check `robots.txt` before scraping
- ✅ Respect rate limits (add delays between requests)
- ✅ Comply with website terms of service
- ✅ Consider using official APIs or data downloads instead
- ✅ Contact organizations for bulk data access

### Data Quality
- Government websites may have inconsistent formats
- PDF parsing is error-prone (complex layouts)
- Drug names may differ between sources (need standardization)
- Some sources may require manual download and CSV conversion

### Recommended Approach
1. **Try official data downloads first** (CSV/Excel)
2. **Contact agencies** for bulk data access
3. **Web scraping as last resort** (with permission)

### Contact Information
- **MoHFW**: Contact via website for NLEM data
- **Jan Aushadhi**: janaushadhi.helpdesk@gov.in
- **WHO**: Contact via publications portal
- **CDSCO**: dcgi.cdsco@gov.in

## Execution Report

After running pipelines, a comprehensive report is generated:

```
================================================================================
Pipeline Execution Report
================================================================================

Phase 4 - NLEM Ingestion:        ✅ Success (412 entities)
Phase 4 - Jan Aushadhi Prices:    ✅ Success (1,523 entities)
Phase 4 - WHO Guidelines:         ✅ Success (12 entities)
Phase 5 - CDSCO Approvals:        ✅ Success (9,847 entities)

Total Entities: 11,794
Total Duration: 1,234.5 seconds
Success Rate: 100%

Data Validation:
  - NLEM mapping success: 98.5%
  - Price data completeness: 100%
  - WHO recommendations extracted: 487
  - CDSCO RxCUI mapping: 87.3%
```

## Next Steps

After pipeline execution:

1. **Review validation report** for any errors
2. **Manually inspect** JSON output files
3. **Load entities into graph database** (Neo4j)
4. **Run Phase 1-5 demos** with real data
5. **Compare** sample vs real data results

## Troubleshooting

### Problem: Download fails
- **Solution**: Check internet connection, website availability, robots.txt

### Problem: PDF parsing errors
- **Solution**: Manually download PDF, inspect structure, refine parser

### Problem: Low RxCUI mapping success (<80%)
- **Solution**: Check drug name variations, use synonyms, manual mapping

### Problem: Empty data files
- **Solution**: Verify data source URLs, check for website structure changes

## Future Enhancements

1. **Incremental updates**: Track changes since last ingestion
2. **Automated scheduling**: Run pipelines weekly/monthly
3. **Data versioning**: Track historical changes
4. **API integrations**: Use official APIs when available
5. **Better NLP**: Improve drug name extraction from PDFs
6. **Multi-language support**: Handle regional language drug names

## License & Attribution

All data sources are property of respective organizations:
- NLEM: Ministry of Health & Family Welfare, Government of India
- Jan Aushadhi: BPPI, Government of India
- WHO Guidelines: World Health Organization
- CDSCO: Central Drugs Standard Control Organization, Government of India

This pipeline is for research and educational purposes only.
