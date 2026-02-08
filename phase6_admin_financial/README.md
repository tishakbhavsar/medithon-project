# Phase 6: Administrative/Financial Readiness (Future-Proofing)

**Status**: Schema Ready | Data Ingestion Not Yet Implemented  
**Philosophy**: "Later integration = attaching nodes, not rewriting schemas"

## Overview

Phase 6 prepares the ontology for future administrative and financial data integration **without breaking existing structures**. The schema is extended with new entity types and predicates, but no real data ingestion is implemented yet.

This is pure **future-proofing** - creating hooks that allow seamless integration later without schema rewrites.

## What Was Added

### New Entity Types

1. **BillingCode** - Reimbursement codes (HCPCS, ICD-10, ATC)
   - Code system, code number, description
   - Billable unit, reimbursement amount
   - Effective date

2. **InsurancePlan** - Coverage schemes and formularies
   - Plan ID, name, type (government/private)
   - Coverage tier, formulary list
   - Examples: CGHS, PM-JAY, ECHS

3. **PriorAuthorization** - PA requirements and workflows
   - Drug-plan specific requirements
   - Criteria, documentation needed
   - Turnaround time

### New Predicates

1. **has_billing_code**: Drug → BillingCode
2. **covered_by**: Drug ← InsurancePlan
3. **requires_prior_authorization**: Drug → PriorAuthorization

## Design Principle

```
❌ BAD: Rewrite existing schemas when new requirements emerge
✅ GOOD: Extend ontology by attaching new nodes

Existing Structure (Phases 1-5):
DrugMolecule → MOAFact → ClinicalTrial → Guideline → Approval

Phase 6 Extension (no modifications to above):
DrugMolecule → BillingCode
DrugMolecule ← InsurancePlan
DrugMolecule → PriorAuthorization
```

**Zero disruption** to existing entities and predicates.

## Complete Drug Record After Phase 6

```
DrugMolecule (rxcui=198440, inn_name="epinephrine")
  |
  |--- has_moa ----------------> MOAFact (Phase 2)
  |--- approved_for -----------> Condition (Phase 0)
  |--- studied_in -------------> ClinicalTrial (Phase 3)
  |--- guideline_recommended --> GuidelineRecommendation (Phase 4)
  |--- has_regulatory_status --> Approval (Phase 5)
  |
  |--- has_billing_code -------> BillingCode (HCPCS J0171) ⭐ NEW
  |<--- covers --------------- InsurancePlan (CGHS) ⭐ NEW
  |--- requires_prior_auth ----> PriorAuthorization ⭐ NEW
```

## Placeholder Clients

Three clients demonstrate the schema structure with placeholder data:

### 1. BillingCodeClient
**Purpose**: Query billing/reimbursement codes  
**Data Source (future)**: CMS HCPCS codes, ICD-10, ATC  
**File**: [phase6_admin_financial/billing_code_client.py](phase6_admin_financial/billing_code_client.py)

```python
from phase6_admin_financial.billing_code_client import BillingCodeClient

client = BillingCodeClient()
code = client.get_billing_code_for_drug("198440")
# Returns: BillingCode(code="J0171", system="HCPCS", reimbursement=₹150)
```

### 2. InsurancePlanClient
**Purpose**: Query insurance plans and coverage  
**Data Source (future)**: CGHS, PM-JAY, ECHS formularies  
**File**: [phase6_admin_financial/insurance_plan_client.py](phase6_admin_financial/insurance_plan_client.py)

```python
from phase6_admin_financial.insurance_plan_client import InsurancePlanClient

client = InsurancePlanClient()
covered = client.check_coverage("CGHS", "198440")
schemes = client.get_government_schemes()
# Returns: List of government insurance plans
```

### 3. PriorAuthorizationClient
**Purpose**: Query PA requirements  
**Data Source (future)**: Insurance plan PA policies  
**File**: [phase6_admin_financial/prior_auth_client.py](phase6_admin_financial/prior_auth_client.py)

```python
from phase6_admin_financial.prior_auth_client import PriorAuthorizationClient

client = PriorAuthorizationClient()
required = client.check_prior_auth_required("198440", "CGHS")
pa = client.get_prior_auth_details("198440", "CGHS")
# Returns: PriorAuthorization with criteria, turnaround time
```

## Demo

Run the Phase 6 demo to see the complete future-proofing design:

```bash
python demo_phase6_admin_financial.py
```

**Demo includes:**
1. Ontology extensions (entities + predicates)
2. Billing code hook demonstration
3. Insurance coverage hook demonstration
4. Prior authorization hook demonstration
5. Complete drug record (all phases integrated)
6. Example queries for future integration
7. Integration roadmap

## Example Queries (After Full Integration)

### Query 1: Find drugs covered by CGHS with no prior auth
```cypher
MATCH (drug:Drug)<-[:covers]-(plan:InsurancePlan {plan_id: "CGHS"})
WHERE NOT (drug)-[:requires_prior_authorization]->(:PriorAuthorization {required: true})
RETURN drug.inn_name, drug.rxcui
```

**Use case**: Quick prescribing for CGHS patients

### Query 2: Get complete cost picture for a drug
```cypher
MATCH (drug:Drug {rxcui: "198440"})
OPTIONAL MATCH (drug)-[:has_billing_code]->(billing:BillingCode)
OPTIONAL MATCH (drug)<-[:covers]-(plan:InsurancePlan)
RETURN drug.inn_name,
       billing.reimbursement_amount_inr AS reimbursement,
       COLLECT(plan.plan_name) AS covered_by_plans
```

**Use case**: Patient cost counseling

### Query 3: Find alternatives without prior auth
```cypher
MATCH (condition:Condition)<-[:approved_for]-(drug:Drug)
WHERE condition.icd10 = "I10"  // Hypertension
  AND NOT (drug)-[:requires_prior_authorization]->(:PriorAuthorization {required: true})
RETURN drug.inn_name, drug.rxcui
ORDER BY drug.inn_name
```

**Use case**: Clinical decision support

### Query 4: Compare coverage across plans
```cypher
MATCH (condition:Condition {icd10: "E11"})<-[:approved_for]-(drug:Drug)
MATCH (drug)<-[:covers]-(plan:InsurancePlan)
RETURN drug.inn_name,
       COLLECT(plan.plan_name) AS covered_plans,
       COUNT(plan) AS coverage_count
ORDER BY coverage_count DESC
```

**Use case**: Policy analysis and formulary comparison

## Future Integration Roadmap

### Phase 6.1: Billing Codes (2-3 weeks)
- Download HCPCS code list from CMS
- Parse CSV and map to RxCUI
- Create BillingCode entities
- Load into graph database

**Data Source**: https://www.cms.gov/medicare/coding-billing/healthcare-common-procedure-system

### Phase 6.2: Government Insurance (3-4 weeks)
- Download CGHS formulary (PDF)
- Download PM-JAY package rates
- Download ECHS formulary
- Parse and create InsurancePlan entities
- Load into graph database

**Data Sources**:
- CGHS: https://cghs.gov.in/
- PM-JAY: https://pmjay.gov.in/
- ECHS: https://echs.gov.in/

### Phase 6.3: Prior Authorization (2-3 weeks)
- Extract PA requirements from formularies
- Map criteria and documentation needs
- Create PriorAuthorization entities
- Load into graph database

**Data Source**: Insurance plan policy documents

### Phase 6.4: Integration Testing (2 weeks)
- Test queries across all phases
- Validate data completeness
- Build clinical decision support queries
- Performance optimization

**Total Timeline**: 9-12 weeks

## Government Schemes to Integrate

### 1. CGHS (Central Government Health Scheme)
- **Coverage**: Central Government employees & pensioners
- **Website**: https://cghs.gov.in/
- **Data**: Formulary list, empaneled hospitals
- **Format**: PDF lists (need parsing)

### 2. PM-JAY (Ayushman Bharat)
- **Coverage**: Bottom 40% economically vulnerable families
- **Website**: https://pmjay.gov.in/
- **Coverage Amount**: ₹5 lakh per family per year
- **Data**: Package rates, empaneled hospitals
- **API**: Check if API available

### 3. ECHS (Ex-Servicemen Contributory Health Scheme)
- **Coverage**: Ex-servicemen and dependents
- **Website**: https://echs.gov.in/
- **Data**: Formulary, polyclinics
- **Format**: PDF lists

### 4. State Government Schemes
- Karnataka: Vajpayee Arogyashri
- Tamil Nadu: Chief Minister's Comprehensive Health Insurance Scheme
- Rajasthan: Bhamashah Swasthya Bima Yojana
- *Note*: Each state has different formulary and coverage

### 5. Private Insurance
- Major players: ICICI Lombard, Star Health, Max Bupa
- *Note*: Need partnerships or public formulary data

## Clinical Decision Support Use Cases

When integrated with decision support system:

1. **Doctor prescribes drug**
2. **System checks**: `drug.rxcui → requires_prior_authorization → pa.required`
3. **If PA required**:
   - Alert doctor
   - Show criteria needed
   - Show documentation required
   - Show turnaround time
   - **Suggest alternatives without PA** (if available)

Example workflow:
```
Doctor prescribes: epinephrine (RxCUI=198440) for CGHS patient

System checks:
  ✅ Covered by CGHS
  ⚠️  Prior authorization required (7 days)
  
Criteria needed:
  - Failed first-line therapy
  - Documented disease severity
  - No contraindications

Documentation required:
  - Medical records (last 6 months)
  - Previous treatment history
  - Current lab reports

Alternatives without PA:
  - adrenalin (RxCUI=...)
  - [other alternatives]
```

## Real-World Complexity

1. **Criteria Variability**: PA criteria differ by plan, indication, patient age
2. **Step Therapy**: Some plans require trying cheaper alternatives first
3. **Quantity Limits**: PA may be needed for quantities above limit
4. **Indication-Specific**: Same drug may need PA for one indication but not another
5. **Temporal**: PA is time-limited (e.g., valid for 6 months)

## Benefits of This Approach

✅ **Zero disruption** to existing Phases 1-5  
✅ **Schema ready** for future integration  
✅ **No code rewrite** needed when data becomes available  
✅ **Queries work** across all phases seamlessly  
✅ **Extensible** - can add more admin/financial nodes later  

## Directory Structure

```
phase6_admin_financial/
├── billing_code_client.py          # HCPCS/ICD-10/ATC codes
├── insurance_plan_client.py        # CGHS/PM-JAY/ECHS coverage
└── prior_auth_client.py            # PA requirements
```

## Integration Notes

Each client file contains extensive integration notes:
- Data sources and URLs
- Download methods
- Parsing strategies
- RxCUI mapping approaches
- Graph patterns
- Example queries

## Next Steps

### When Admin/Financial Integration Needed:
1. Implement real data ingesters
2. Attach new nodes to existing graph
3. **No schema rewrite required!**

### Continue to Phase 7 (Optional):
- Graph database integration (Neo4j)
- Clinical decision support engine
- REST API layer
- Web interface

## Summary

Phase 6 demonstrates **future-proof ontology design**:
- Extended schema with 3 new entities, 3 new predicates
- Zero modifications to existing structures
- Placeholder clients show schema readiness
- Real data ingestion deferred until needed
- **"Later integration = attaching nodes, not rewriting schemas"**

🎯 **Mission accomplished**: System ready for admin/financial integration without disruption!
