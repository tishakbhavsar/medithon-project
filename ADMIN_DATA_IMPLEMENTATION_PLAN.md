# Admin Data Implementation Plan

## Current Status

✅ **Phase 6 Schema Complete** - Ontology extended with:
- `BillingCode`, `InsurancePlan`, `PriorAuthorization` entities
- `has_billing_code`, `covered_by`, `requires_prior_authorization` predicates

⚠️ **Placeholder Data Only** - Current clients return mock data

## Admin/Financial Data Sources for India

### 1. Essential Medicines Lists (ALREADY HAVE ✅)

**Data**: National List of Essential Medicines (NLEM) 2022
- **File**: `data/raw/nlem_2022_sample.csv`
- **Contains**: INN names, categories, dosage forms, strengths
- **Use Case**: Essential medicines coverage, pricing benchmarks

**Integration Needed**:
- Parse NLEM → Create `InsurancePlan` for government schemes
- Link drugs to CGHS/PM-JAY coverage
- Mark as "Essential" drugs (no PA required)

### 2. Jan Aushadhi Scheme (ALREADY HAVE ✅)

**Data**: Pradhan Mantri Bhartiya Janaushadhi Pariyojana
- **File**: `data/raw/jan_aushadhi_sample.csv`
- **Contains**: Generic drugs with subsidized pricing
- **Use Case**: Affordable drug alternatives, pricing data

**Integration Needed**:
- Create `BillingCode` entries with Jan Aushadhi pricing
- Link to `InsurancePlan` (PM-JAY, subsidized scheme)
- Track availability across Jan Aushadhi Kendras

### 3. CDSCO Approvals (ALREADY HAVE ✅)

**Data**: Drug approvals from Central Drugs Standard Control Organisation
- **File**: `data/raw/cdsco_approvals_sample.csv`
- **Contains**: Drug approvals, dates, manufacturers
- **Use Case**: Regulatory status, market availability

**Integration Needed**:
- Already integrated in Phase 5 (regulatory)
- Can link to billing/reimbursement dates

### 4. CGHS (Central Government Health Scheme) - TO IMPLEMENT

**Data Source**: CGHS formulary and rate lists
- **URL**: https://cghs.gov.in/
- **Contains**: 
  - Approved drug list
  - Ceiling prices
  - Rate list for procedures
  - Empanelled facilities

**Integration Needed**:
- Scrape CGHS rate lists
- Create `InsurancePlan` for CGHS
- Link drugs to CGHS coverage
- Add ceiling prices as `BillingCode`

### 5. PM-JAY (Ayushman Bharat) - TO IMPLEMENT

**Data Source**: National Health Authority
- **URL**: https://pmjay.gov.in/
- **Contains**:
  - Health Benefit Packages (HBP)
  - Package rates
  - Procedure codes
  - Drug inclusions

**Integration Needed**:
- Parse PM-JAY health benefit packages
- Create `InsurancePlan` for Ayushman Bharat
- Link procedures/drugs to PM-JAY coverage
- Track state-specific variations

### 6. ECHS (Ex-Servicemen Health Scheme) - TO IMPLEMENT

**Data Source**: ECHS polyclinics and coverage
- **URL**: https://echs.gov.in/
- **Contains**:
  - Authorized drug list
  - Empanelled hospitals
  - Treatment protocols
  - Reimbursement rates

**Integration Needed**:
- Scrape ECHS formulary
- Create `InsurancePlan` for ECHS
- Link to defense-specific coverage

### 7. NPPA (National Pharmaceutical Pricing Authority) - HIGH PRIORITY

**Data Source**: Drug price ceiling data
- **URL**: https://www.nppaindia.nic.in/
- **Contains**:
  - Ceiling prices for essential drugs
  - DPCO (Drug Price Control Order) list
  - Retail prices
  - Maximum retail price (MRP)

**Integration Needed**:
- Scrape NPPA ceiling price lists
- Create `BillingCode` with official prices
- Track price revisions
- Link to NLEM drugs

### 8. Schedule H / H1 Classification - PRIORITY

**Data Source**: Drug schedules for prescription requirements
- **Contains**:
  - Schedule H (prescription-only)
  - Schedule H1 (restricted antibiotics)
  - Schedule X (controlled substances)

**Integration Needed**:
- Create `PriorAuthorization` requirements
- Link to prescription restrictions
- Track antibiotic stewardship requirements

### 9. State Health Schemes - FUTURE

**Data Sources**: State-specific insurance schemes
- **Examples**:
  - Rajiv Aarogyasri (Telangana/AP)
  - Karunya Benevolent Fund (Kerala)
  - Vajpayee Arogyashree (Karnataka)
  - RSBY variations by state

## Implementation Priority

### Phase 1: High-Value, Available Data (Week 1-2)

**1. NLEM Integration** ⭐
- Parse existing NLEM CSV
- Create CGHS/PM-JAY coverage based on NLEM inclusion
- Mark essential vs. non-essential
- **Estimated Time**: 2 days

**2. Jan Aushadhi Pricing** ⭐
- Parse Jan Aushadhi CSV
- Create billing codes with subsidized prices
- Link to PM-JAY scheme
- **Estimated Time**: 2 days

**3. Schedule Classification** ⭐
- Create schedule mapping (H, H1, X)
- Add prior authorization requirements
- Link to antibiotic stewardship
- **Estimated Time**: 1 day

**Output**: Real coverage data for ~20 essential drugs

### Phase 2: Government Scheme Data (Week 3-4)

**1. NPPA Price Data Scraper**
- Scrape NPPA ceiling prices
- Parse DPCO drug list
- Create billing codes with official prices
- **Estimated Time**: 3-4 days

**2. CGHS Formulary Scraper**
- Scrape CGHS rate lists
- Parse drug formulary
- Create insurance plan entities
- **Estimated Time**: 3-4 days

**Output**: Comprehensive pricing + CGHS coverage

### Phase 3: PM-JAY Integration (Week 5-6)

**1. PM-JAY Package Parser**
- Parse health benefit packages
- Extract drug inclusions
- Map procedure codes
- **Estimated Time**: 4-5 days

**2. State Variation Tracking**
- Track state-specific PM-JAY variations
- Document coverage differences
- **Estimated Time**: 2-3 days

**Output**: Complete PM-JAY coverage mapping

### Phase 4: Advanced Features (Week 7-8)

**1. ECHS Integration**
- Scrape ECHS formulary
- Create defense-specific coverage
- **Estimated Time**: 3 days

**2. Prior Authorization Rules**
- Extract PA requirements from schemes
- Create workflow entities
- Track turnaround times
- **Estimated Time**: 4 days

**Output**: Complete admin/financial coverage

## Technical Implementation

### 1. Data Pipeline Architecture

```
Raw Data Sources
    ↓
Scrapers/Parsers (Python)
    ↓
Standardization Layer
    ↓
Admin Financial Ingestion Service
    ↓
Ontology Entities (BillingCode, InsurancePlan, PriorAuth)
    ↓
Knowledge Graph (Neo4j)
```

### 2. New Files to Create

```
phase6_admin_financial/
├── scrapers/
│   ├── nppa_scraper.py          # Scrape NPPA ceiling prices
│   ├── cghs_scraper.py          # Scrape CGHS formulary
│   ├── pmjay_scraper.py         # Parse PM-JAY packages
│   └── echs_scraper.py          # Scrape ECHS data
├── parsers/
│   ├── nlem_parser.py           # Parse NLEM CSV
│   ├── jan_aushadhi_parser.py  # Parse Jan Aushadhi CSV
│   └── schedule_parser.py       # Parse drug schedules
├── data_sources/
│   ├── nppa_prices.csv          # Downloaded NPPA data
│   ├── cghs_formulary.json      # Scraped CGHS data
│   ├── pmjay_packages.json      # PM-JAY packages
│   └── drug_schedules.csv       # Schedule classifications
└── pipelines/
    ├── nlem_ingestion.py        # NLEM → Knowledge Graph
    ├── pricing_ingestion.py     # Prices → BillingCode
    └── coverage_ingestion.py    # Coverage → InsurancePlan
```

### 3. Data Models

**Billing Code (from NPPA/Jan Aushadhi)**:
```python
BillingCode(
    code="NPPA_001",
    code_system="NPPA",
    description="Metformin 500mg",
    billable_unit="tablet",
    reimbursement_amount_inr=2.50,
    effective_date="2022-01-01"
)
```

**Insurance Plan (from CGHS/PM-JAY)**:
```python
InsurancePlan(
    plan_id="CGHS_2024",
    plan_name="Central Government Health Scheme",
    plan_type="government",
    coverage_tier="standard",
    formulary_list=["metformin", "amlodipine", ...],
    region="India"
)
```

**Prior Authorization (from Schedule H1)**:
```python
PriorAuthorization(
    plan_id="CGHS",
    drug_rxcui="198440",
    required=True,
    criteria="Schedule H1 - Antibiotic Stewardship",
    documentation_needed=["prescription", "indication"],
    turnaround_time_days=0  # Immediate if criteria met
)
```

## Quick Start: NLEM Integration

Let's start with NLEM since we already have the data:

**Step 1: Create NLEM Parser**
```python
# phase6_admin_financial/parsers/nlem_parser.py

import pandas as pd
from typing import List, Dict

def parse_nlem(csv_path: str) -> List[Dict]:
    """Parse NLEM CSV into structured data."""
    df = pd.read_csv(csv_path)
    
    drugs = []
    for _, row in df.iterrows():
        drugs.append({
            "inn_name": row["INN Name"].strip(),
            "category": row["Category"],
            "dosage_forms": row["Dosage Forms"],
            "strengths": row["Strengths"],
            "section": row["Section"],
            "essential": True,
            "nlem_year": 2022
        })
    
    return drugs
```

**Step 2: Create Coverage Mapper**
```python
# phase6_admin_financial/pipelines/nlem_ingestion.py

from phase6_admin_financial.parsers.nlem_parser import parse_nlem
from ontology.entities import InsurancePlan, DrugMolecule

def create_nlem_coverage():
    """Create insurance plans based on NLEM inclusion."""
    
    # Parse NLEM
    nlem_drugs = parse_nlem("data/raw/nlem_2022_sample.csv")
    
    # Create CGHS plan (covers all NLEM drugs)
    cghs = InsurancePlan(
        plan_id="CGHS_2024",
        plan_name="Central Government Health Scheme",
        plan_type="government",
        coverage_tier="standard",
        formulary_list=[d["inn_name"] for d in nlem_drugs],
        region="India"
    )
    
    # Create PM-JAY plan (covers all NLEM drugs)
    pmjay = InsurancePlan(
        plan_id="PMJAY_2024",
        plan_name="Pradhan Mantri Jan Arogya Yojana",
        plan_type="government",
        coverage_tier="basic",
        formulary_list=[d["inn_name"] for d in nlem_drugs],
        region="India"
    )
    
    return cghs, pmjay, nlem_drugs
```

**Step 3: Test Integration**
```python
# test_nlem_integration.py

from phase6_admin_financial.pipelines.nlem_ingestion import create_nlem_coverage

cghs, pmjay, nlem_drugs = create_nlem_coverage()

print(f"✅ CGHS covers {len(cghs.formulary_list)} drugs")
print(f"✅ PM-JAY covers {len(pmjay.formulary_list)} drugs")
print(f"✅ NLEM 2022: {len(nlem_drugs)} essential medicines")

# Check coverage
metformin_covered = "Metformin" in cghs.formulary_list
print(f"Metformin covered by CGHS: {metformin_covered}")
```

## Validation & Quality Checks

1. **Coverage Validation**:
   - Verify all NLEM drugs have insurance coverage
   - Check for missing pricing data
   - Validate scheme-specific inclusions

2. **Price Validation**:
   - Compare Jan Aushadhi vs NPPA ceiling prices
   - Flag anomalies (prices > ceiling)
   - Track price updates

3. **Authorization Validation**:
   - Verify Schedule H1 drugs have PA requirements
   - Check antibiotic stewardship rules
   - Validate turnaround times

## Success Metrics

**Phase 1 Success**:
- ✅ 20+ essential drugs with real coverage data
- ✅ NLEM integration complete
- ✅ Jan Aushadhi pricing integrated
- ✅ Schedule classifications added

**Phase 2 Success**:
- ✅ NPPA ceiling prices for 100+ drugs
- ✅ CGHS formulary integrated
- ✅ Real billing codes created

**Phase 3 Success**:
- ✅ PM-JAY package mapping complete
- ✅ State variations documented
- ✅ 500+ drugs with coverage data

**Phase 4 Success**:
- ✅ ECHS integration complete
- ✅ Prior authorization rules implemented
- ✅ 1000+ drugs with full admin/financial data

## Next Steps

**Immediate (Today)**:
1. Create NLEM parser
2. Test NLEM ingestion
3. Create basic coverage mapping

**This Week**:
1. Integrate Jan Aushadhi pricing
2. Add Schedule classifications
3. Validate first 20 drugs

**This Month**:
1. Build NPPA scraper
2. Integrate CGHS formulary
3. Scale to 100+ drugs

Would you like me to start with **NLEM integration** since we already have the data?
