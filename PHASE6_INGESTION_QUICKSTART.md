# Phase 6 Ingestion Quick Start Guide

## Installation

No additional dependencies required beyond the base MediThon26 requirements.

## Quick Examples

### 1. Ingest Single Drug (All Data)

```python
from phase6_admin_financial.admin_financial_ingestion_service import ingest_drug_admin_data

# Ingest all admin/financial data for epinephrine
result = ingest_drug_admin_data("198440", "epinephrine")

print(f"Billing codes: {len(result.billing_codes)}")
print(f"Insurance plans: {len(result.insurance_plans)}")
print(f"PA required: {result.requires_prior_authorization()}")
```

### 2. Batch Ingestion

```python
from phase6_admin_financial.admin_financial_ingestion_service import AdminFinancialIngestionService

drugs = [
    {"rxcui": "198440", "inn": "epinephrine"},
    {"rxcui": "197361", "inn": "heparin"},
    {"rxcui": "153165", "inn": "lisinopril"}
]

service = AdminFinancialIngestionService()
results = service.ingest_batch(drugs)

# Get summary
summary = service.get_batch_summary(results)
print(f"Total drugs processed: {summary['total_drugs']}")
print(f"Success rate: {summary['success_rate']}")
```

### 3. Ingest from CSV Files

```python
from phase6_admin_financial.billing_code_client import BillingCodeClient
from phase6_admin_financial.insurance_plan_client import InsurancePlanClient
from phase6_admin_financial.prior_auth_client import PriorAuthorizationClient

# Billing codes
billing_client = BillingCodeClient(use_cache=False)
count = billing_client.ingest_from_csv('data/billing_codes.csv')
print(f"Ingested {count} billing codes")

# Insurance plans
insurance_client = InsurancePlanClient(use_cache=False)
count = insurance_client.ingest_from_csv('data/insurance_plans.csv')
print(f"Ingested {count} insurance plans")

# Prior authorizations
pa_client = PriorAuthorizationClient(use_cache=False)
count = pa_client.ingest_from_csv('data/prior_auth.csv')
print(f"Ingested {count} PA requirements")
```

### 4. Check Drug Coverage

```python
from phase6_admin_financial.insurance_plan_client import InsurancePlanClient

client = InsurancePlanClient()

# Check if specific plan covers drug
covered = client.check_coverage("CGHS", "198440")
print(f"CGHS coverage: {'Yes' if covered else 'No'}")

# Find all plans covering drug
plans = client.get_plans_covering_drug("198440")
print(f"Covered by {len(plans)} plans:")
for plan in plans:
    print(f"  - {plan.plan_name}")
```

### 5. Check Prior Authorization

```python
from phase6_admin_financial.prior_auth_client import PriorAuthorizationClient

client = PriorAuthorizationClient()

# Check if PA required
required = client.check_prior_auth_required("198440", "CGHS")
print(f"PA required: {required}")

if required:
    # Get details
    pa = client.get_prior_auth_details("198440", "CGHS")
    print(f"Turnaround: {pa.turnaround_days} days")
    print(f"Criteria: {', '.join(pa.criteria)}")
```

### 6. Data Quality Validation

```python
from phase6_admin_financial.data_quality import (
    validate_billing_code,
    validate_insurance_plan,
    validate_batch
)

# Validate single entity
validation = validate_billing_code(billing_code)
if validation.is_valid:
    print("✅ Valid billing code")
else:
    print(f"❌ Errors: {validation.errors}")

# Validate batch
results = validate_batch(
    billing_codes=all_codes,
    insurance_plans=all_plans,
    prior_authorizations=all_pas
)
print(f"Valid codes: {results['billing_codes']['valid']}/{results['billing_codes']['total']}")
```

### 7. Deduplication

```python
from phase6_admin_financial.data_quality import (
    deduplicate_billing_codes,
    deduplicate_insurance_plans
)

# Deduplicate billing codes
unique_codes = deduplicate_billing_codes(all_codes)
print(f"Reduced from {len(all_codes)} to {len(unique_codes)} codes")

# Deduplicate and merge insurance plans
unique_plans = deduplicate_insurance_plans(all_plans)
```

## CSV File Formats

### billing_codes.csv
```csv
rxcui,code,code_system,description,billable_unit,reimbursement_inr,effective_date
198440,J0171,HCPCS,"Injection, epinephrine, 0.1 mg",per 0.1 mg,150.00,2025-01-01
197361,J1644,HCPCS,"Injection, heparin sodium, per 1000 units",per 1000 units,200.00,2025-01-01
```

### insurance_plans.csv
```csv
plan_id,plan_name,plan_type,country,coverage_tier,formulary_list
CGHS,Central Government Health Scheme,government,India,comprehensive,198440;197361;153165
PMJAY,Ayushman Bharat PM-JAY,government,India,basic,198440;153165
```

### prior_auth.csv
```csv
drug_rxcui,insurance_plan_id,required,criteria,documentation_required,turnaround_days
198440,CGHS,true,Failed first-line therapy;Documented disease severity,Medical records;Lab reports,7
153165,CGHS,false,,,0
```

## Common Workflows

### Workflow 1: Initial Data Load

```python
# 1. Load billing codes
billing_client = BillingCodeClient(use_cache=False)
billing_client.ingest_from_csv('hcpcs_codes.csv')

# 2. Load insurance plans
insurance_client = InsurancePlanClient(use_cache=False)
insurance_client.ingest_from_csv('government_schemes.csv')

# 3. Load PA requirements
pa_client = PriorAuthorizationClient(use_cache=False)
pa_client.ingest_from_csv('pa_requirements.csv')

print("✅ Initial data load complete")
```

### Workflow 2: Clinical Decision Support

```python
def check_prescription_feasibility(drug_rxcui, insurance_plan_id):
    """Check if a drug can be prescribed under an insurance plan."""
    
    # Get all data
    result = ingest_drug_admin_data(drug_rxcui, "unknown")
    
    # Check coverage
    insurance_client = InsurancePlanClient()
    covered = insurance_client.check_coverage(insurance_plan_id, drug_rxcui)
    
    if not covered:
        return {
            "prescribable": False,
            "reason": "Not covered by insurance plan"
        }
    
    # Check PA requirement
    pa_client = PriorAuthorizationClient()
    pa_required = pa_client.check_prior_auth_required(drug_rxcui, insurance_plan_id)
    
    if pa_required:
        pa = pa_client.get_prior_auth_details(drug_rxcui, insurance_plan_id)
        return {
            "prescribable": True,
            "requires_pa": True,
            "turnaround_days": pa.turnaround_days,
            "criteria": pa.criteria
        }
    
    return {
        "prescribable": True,
        "requires_pa": False
    }

# Usage
result = check_prescription_feasibility("198440", "CGHS")
if result["requires_pa"]:
    print(f"⚠️ PA required ({result['turnaround_days']} days)")
```

### Workflow 3: Formulary Comparison

```python
def compare_plan_coverage(plan_ids, drug_list):
    """Compare coverage across multiple insurance plans."""
    
    client = InsurancePlanClient()
    comparison = {}
    
    for plan_id in plan_ids:
        plan = client.get_plan_by_id(plan_id)
        if not plan:
            continue
        
        covered_drugs = []
        for drug_rxcui in drug_list:
            if client.check_coverage(plan_id, drug_rxcui):
                covered_drugs.append(drug_rxcui)
        
        comparison[plan_id] = {
            "plan_name": plan.plan_name,
            "covered_count": len(covered_drugs),
            "covered_drugs": covered_drugs
        }
    
    return comparison

# Usage
plans = ["CGHS", "PMJAY", "ECHS"]
drugs = ["198440", "197361", "153165"]
comparison = compare_plan_coverage(plans, drugs)

for plan_id, data in comparison.items():
    print(f"{data['plan_name']}: {data['covered_count']}/{len(drugs)} drugs covered")
```

## Error Handling

```python
from phase6_admin_financial.admin_financial_ingestion_service import AdminFinancialIngestionService

service = AdminFinancialIngestionService()

try:
    result = service.ingest_drug_admin_data("198440", "epinephrine")
    
    # Check for errors
    if result.errors:
        print("❌ Errors occurred:")
        for error in result.errors:
            print(f"  - {error}")
    
    # Check for warnings
    if result.warnings:
        print("⚠️  Warnings:")
        for warning in result.warnings:
            print(f"  - {warning}")
    
except Exception as e:
    print(f"❌ Ingestion failed: {e}")
```

## Configuration

### Use Cache vs. Live Data

```python
# Use placeholder data (for testing)
client = BillingCodeClient(use_cache=True)

# Use only ingested data (for production)
client = BillingCodeClient(use_cache=False)
```

### Selective Ingestion

```python
# Ingest only specific data types
result = service.ingest_drug_admin_data(
    drug_rxcui="198440",
    drug_inn="epinephrine",
    include_billing=True,      # Include billing codes
    include_insurance=False,   # Skip insurance
    include_prior_auth=False   # Skip PA
)
```

## Performance Tips

1. **Use batch ingestion** for multiple drugs
2. **Enable caching** during development
3. **Use coverage index** for fast lookups
4. **Deduplicate data** before querying
5. **Validate data** before persisting to graph

## Troubleshooting

### Issue: No billing codes found
```python
# Check if RxCUI is valid
# Check if using cache mode
client = BillingCodeClient(use_cache=True)  # Will show placeholder data
```

### Issue: Insurance plan not found
```python
# List all available plans
client = InsurancePlanClient()
plans = client.get_government_schemes()
print([p.plan_id for p in plans])
```

### Issue: CSV ingestion fails
```python
# Check CSV format matches expected columns
# Ensure proper encoding (UTF-8)
# Verify file path is correct
```

## Running the Demo

```bash
# Complete ingestion demo
python demo_phase6_ingestion.py

# Original Phase 6 demo (ontology structure)
python demo_phase6_admin_financial.py
```

## Next Steps

1. Create your own CSV files with real data
2. Integrate with graph database persistence
3. Build clinical decision support queries
4. Set up periodic data updates

For more details, see:
- `PHASE6_INGESTION_SUMMARY.md` - Complete implementation details
- `phase6_admin_financial/README.md` - Architecture overview
- `demo_phase6_ingestion.py` - Working examples
