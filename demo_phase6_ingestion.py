"""
Phase 6 Ingestion Demo: Administrative/Financial Data
======================================================

This demo showcases the complete ingestion pipeline for Phase 6
administrative and financial data:

1. Billing Codes (HCPCS, ATC)
2. Insurance Coverage (CGHS, PM-JAY, ECHS)
3. Prior Authorization Requirements

Features demonstrated:
- Single drug ingestion
- Batch ingestion
- CSV file ingestion
- Real-time API queries (RxNorm -> ATC)
- Complete integration with ontology
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from phase6_admin_financial.admin_financial_ingestion_service import (
    AdminFinancialIngestionService,
    ingest_drug_admin_data
)
from phase6_admin_financial.billing_code_client import BillingCodeClient
from phase6_admin_financial.insurance_plan_client import InsurancePlanClient
from phase6_admin_financial.prior_auth_client import PriorAuthorizationClient
from ontology.entities import BillingCode, InsurancePlan, PriorAuthorization


def demo_single_drug_ingestion():
    """Demo 1: Ingest administrative data for a single drug."""
    print("=" * 80)
    print("DEMO 1: Single Drug Ingestion")
    print("=" * 80)
    
    # Example: Epinephrine (adrenaline)
    drug_rxcui = "198440"
    drug_inn = "epinephrine"
    
    print(f"\nIngesting admin/financial data for: {drug_inn} (RxCUI: {drug_rxcui})")
    print("-" * 80)
    
    # Create ingestion service
    service = AdminFinancialIngestionService()
    
    # Ingest all data
    result = service.ingest_drug_admin_data(drug_rxcui, drug_inn)
    
    # Display results
    print(f"\n✅ Ingestion Complete!")
    print(f"\nBilling Codes Found: {len(result.billing_codes)}")
    for code in result.billing_codes:
        print(f"  - {code.code_system} {code.code}: {code.description}")
        print(f"    Reimbursement: ₹{code.reimbursement_amount_inr}")
    
    print(f"\nInsurance Coverage: {len(result.insurance_plans)} plans")
    for plan in result.insurance_plans:
        print(f"  - {plan.plan_name} ({plan.plan_type})")
        print(f"    Coverage Tier: {plan.coverage_tier}")
    
    print(f"\nPrior Authorization: {len(result.prior_authorizations)} requirements")
    for pa in result.prior_authorizations:
        if pa.required:
            print(f"  - {pa.insurance_plan_id}: PA REQUIRED")
            print(f"    Turnaround: {pa.turnaround_days} days")
            print(f"    Criteria: {', '.join(pa.criteria[:2])}")
        else:
            print(f"  - {pa.insurance_plan_id}: No PA required")
    
    # Show summary
    print(f"\n📊 Summary:")
    summary = result.get_summary()
    for key, value in summary.items():
        if key not in ['drug_rxcui', 'drug_inn']:
            print(f"  {key}: {value}")


def demo_batch_ingestion():
    """Demo 2: Batch ingestion for multiple drugs."""
    print("\n\n" + "=" * 80)
    print("DEMO 2: Batch Ingestion")
    print("=" * 80)
    
    # List of drugs to ingest
    drugs = [
        {"rxcui": "198440", "inn": "epinephrine"},
        {"rxcui": "197361", "inn": "heparin"},
        {"rxcui": "153165", "inn": "lisinopril"},
        {"rxcui": "6918", "inn": "metoprolol"},
        {"rxcui": "4493", "inn": "atorvastatin"}
    ]
    
    print(f"\nIngesting data for {len(drugs)} drugs...")
    print("-" * 80)
    
    service = AdminFinancialIngestionService()
    results = service.ingest_batch(drugs)
    
    print(f"\n✅ Batch Ingestion Complete!")
    print(f"\nResults by Drug:")
    print("-" * 80)
    
    for result in results:
        print(f"\n{result.drug_inn} (RxCUI: {result.drug_rxcui})")
        print(f"  Billing Codes: {len(result.billing_codes)}")
        print(f"  Insurance Plans: {len(result.insurance_plans)}")
        print(f"  PA Required: {'Yes' if result.requires_prior_authorization() else 'No'}")
        print(f"  Sources: {result.get_source_summary()}")
    
    # Show batch summary
    print(f"\n📊 Batch Summary:")
    print("-" * 80)
    batch_summary = service.get_batch_summary(results)
    for key, value in batch_summary.items():
        if isinstance(value, dict):
            print(f"  {key}:")
            for k, v in value.items():
                print(f"    {k}: {v}")
        else:
            print(f"  {key}: {value}")


def demo_billing_code_ingestion():
    """Demo 3: Billing code specific ingestion."""
    print("\n\n" + "=" * 80)
    print("DEMO 3: Billing Code Ingestion")
    print("=" * 80)
    
    client = BillingCodeClient(use_cache=True)
    
    print("\n1. Get ATC code from RxNorm (real API call)")
    print("-" * 80)
    
    # Try to get ATC code for metoprolol
    rxcui = "6918"  # metoprolol
    print(f"Looking up ATC code for RxCUI: {rxcui}")
    billing_code = client.get_billing_code_for_drug(rxcui)
    
    if billing_code:
        print(f"✅ Found: {billing_code.code_system} {billing_code.code}")
        print(f"   Description: {billing_code.description}")
    else:
        print("⚠️  No billing code found (API may not have returned ATC)")
    
    print("\n2. Bulk ingestion from dictionary")
    print("-" * 80)
    
    # Sample data for ingestion
    sample_codes = {
        "12345": {
            "code": "J1234",
            "code_system": "HCPCS",
            "description": "Sample injection code",
            "billable_unit": "per 10mg",
            "reimbursement_inr": 250.00
        },
        "67890": {
            "code": "J5678",
            "code_system": "HCPCS",
            "description": "Another sample code",
            "billable_unit": "per dose",
            "reimbursement_inr": 150.00
        }
    }
    
    count = client.ingest_from_dict(sample_codes)
    print(f"✅ Ingested {count} billing codes from dictionary")
    
    # Verify ingestion
    for rxcui in sample_codes.keys():
        code = client.get_billing_code_for_drug(rxcui)
        if code:
            print(f"   RxCUI {rxcui}: {code.code_system} {code.code}")


def demo_insurance_plan_ingestion():
    """Demo 4: Insurance plan specific ingestion."""
    print("\n\n" + "=" * 80)
    print("DEMO 4: Insurance Plan Ingestion")
    print("=" * 80)
    
    client = InsurancePlanClient(use_cache=True)
    
    print("\n1. Ingest a custom insurance plan")
    print("-" * 80)
    
    # Sample plan data
    plan_data = {
        "plan_id": "STATE_GOV_001",
        "plan_name": "State Government Health Scheme",
        "plan_type": "government",
        "country": "India",
        "coverage_tier": "comprehensive",
        "formulary_list": ["198440", "197361", "153165", "6918"],
        "metadata": {
            "state": "Karnataka",
            "beneficiaries": "State government employees"
        }
    }
    
    plan = client.ingest_plan(plan_data)
    print(f"✅ Ingested plan: {plan.plan_name}")
    print(f"   Type: {plan.plan_type}")
    print(f"   Formulary size: {len(plan.formulary_list)} drugs")
    
    print("\n2. Check drug coverage")
    print("-" * 80)
    
    test_drugs = ["198440", "197361", "999999"]
    for drug_rxcui in test_drugs:
        covered = client.check_coverage("STATE_GOV_001", drug_rxcui)
        status = "✅ Covered" if covered else "❌ Not Covered"
        print(f"   Drug {drug_rxcui}: {status}")
    
    print("\n3. Find all plans covering a drug")
    print("-" * 80)
    
    drug_rxcui = "198440"
    covering_plans = client.get_plans_covering_drug(drug_rxcui)
    print(f"   Drug {drug_rxcui} is covered by {len(covering_plans)} plans:")
    for plan in covering_plans[:5]:  # Show first 5
        print(f"     - {plan.plan_name} ({plan.plan_type})")


def demo_prior_auth_ingestion():
    """Demo 5: Prior authorization specific ingestion."""
    print("\n\n" + "=" * 80)
    print("DEMO 5: Prior Authorization Ingestion")
    print("=" * 80)
    
    client = PriorAuthorizationClient(use_cache=True)
    
    print("\n1. Ingest a custom PA requirement")
    print("-" * 80)
    
    # Sample PA data
    pa_data = {
        "drug_rxcui": "12345",
        "insurance_plan_id": "STATE_GOV_001",
        "required": True,
        "criteria": [
            "Specialist consultation required",
            "Failed first-line therapy",
            "Disease severity score > 7"
        ],
        "documentation_required": [
            "Specialist prescription",
            "Previous treatment records",
            "Lab reports (last 3 months)"
        ],
        "turnaround_days": 5,
        "metadata": {
            "category": "High-cost medication"
        }
    }
    
    pa = client.ingest_prior_auth(pa_data)
    print(f"✅ Ingested PA requirement:")
    print(f"   Drug RxCUI: {pa.drug_rxcui}")
    print(f"   Plan: {pa.insurance_plan_id}")
    print(f"   Required: {pa.required}")
    print(f"   Turnaround: {pa.turnaround_days} days")
    print(f"   Criteria: {len(pa.criteria)} requirements")
    
    print("\n2. Check PA requirements")
    print("-" * 80)
    
    test_cases = [
        ("198440", "CGHS"),
        ("153165", "CGHS"),
        ("12345", "STATE_GOV_001")
    ]
    
    for drug_rxcui, plan_id in test_cases:
        required = client.check_prior_auth_required(drug_rxcui, plan_id)
        status = "⚠️  PA REQUIRED" if required else "✅ No PA needed"
        print(f"   Drug {drug_rxcui} + {plan_id}: {status}")


def demo_complete_integration():
    """Demo 6: Complete integration showing all components working together."""
    print("\n\n" + "=" * 80)
    print("DEMO 6: Complete Integration")
    print("=" * 80)
    
    print("\nScenario: A physician wants to prescribe epinephrine")
    print("         Need to check cost and coverage information")
    print("-" * 80)
    
    drug_rxcui = "198440"
    drug_inn = "epinephrine"
    
    # Step 1: Ingest all data
    print(f"\n1. Ingesting data for {drug_inn}...")
    result = ingest_drug_admin_data(drug_rxcui, drug_inn)
    print(f"   ✅ Data retrieved from {result.get_source_summary()}")
    
    # Step 2: Show billing information
    print(f"\n2. Billing Information:")
    if result.has_billing_codes():
        for code in result.billing_codes:
            print(f"   Code: {code.code_system} {code.code}")
            print(f"   Reimbursement: ₹{code.reimbursement_amount_inr}")
    else:
        print("   ⚠️  No billing codes available")
    
    # Step 3: Show coverage
    print(f"\n3. Insurance Coverage:")
    if result.has_insurance_coverage():
        gov_plans = result.get_government_coverage()
        private_plans = result.get_private_coverage()
        
        print(f"   Government schemes: {len(gov_plans)}")
        for plan in gov_plans:
            print(f"     - {plan.plan_name}")
        
        if private_plans:
            print(f"   Private insurance: {len(private_plans)}")
    else:
        print("   ⚠️  No coverage information available")
    
    # Step 4: Check PA requirements
    print(f"\n4. Prior Authorization:")
    if result.requires_prior_authorization():
        print("   ⚠️  Prior authorization required for:")
        for pa in result.prior_authorizations:
            if pa.required:
                print(f"     - {pa.insurance_plan_id} ({pa.turnaround_days} days turnaround)")
                print(f"       Criteria: {', '.join(pa.criteria[:2])}")
    else:
        print("   ✅ No prior authorization required")
    
    # Step 5: Clinical decision support
    print(f"\n5. Clinical Decision Support:")
    print("-" * 80)
    if result.has_insurance_coverage() and not result.requires_prior_authorization():
        print("   ✅ Drug is covered and can be prescribed immediately")
    elif result.has_insurance_coverage() and result.requires_prior_authorization():
        print("   ⚠️  Drug is covered but requires prior authorization")
        print("   ⏱️  Expected approval time: 3-7 days")
    else:
        print("   ⚠️  Coverage information not available")
        print("   💰 Consider checking with patient's insurance provider")


def demo_csv_ingestion_example():
    """Demo 7: Example of CSV-based ingestion (shows format, doesn't execute)."""
    print("\n\n" + "=" * 80)
    print("DEMO 7: CSV Ingestion Format Examples")
    print("=" * 80)
    
    print("\n1. Billing Codes CSV Format:")
    print("-" * 80)
    print("""
    Expected format:
    
    rxcui,code,code_system,description,billable_unit,reimbursement_inr,effective_date
    198440,J0171,HCPCS,"Injection, Adrenalin, epinephrine, 0.1 mg",per 0.1 mg,150.00,2025-01-01
    197361,J1644,HCPCS,"Injection, heparin sodium, per 1000 units",per 1000 units,200.00,2025-01-01
    
    Usage:
    >>> client = BillingCodeClient()
    >>> count = client.ingest_from_csv('billing_codes.csv')
    >>> print(f"Ingested {count} codes")
    """)
    
    print("\n2. Insurance Plans CSV Format:")
    print("-" * 80)
    print("""
    Expected format:
    
    plan_id,plan_name,plan_type,country,coverage_tier,formulary_list
    CGHS,Central Government Health Scheme,government,India,comprehensive,198440;197361;153165
    PMJAY,Ayushman Bharat PM-JAY,government,India,basic,198440;153165
    
    Note: formulary_list is semicolon-separated RxCUIs
    
    Usage:
    >>> client = InsurancePlanClient()
    >>> count = client.ingest_from_csv('insurance_plans.csv')
    >>> print(f"Ingested {count} plans")
    """)
    
    print("\n3. Prior Authorization CSV Format:")
    print("-" * 80)
    print("""
    Expected format:
    
    drug_rxcui,insurance_plan_id,required,criteria,documentation_required,turnaround_days
    198440,CGHS,true,Failed first-line therapy;Documented disease severity,Medical records;Lab reports,7
    153165,CGHS,false,,,0
    
    Note: criteria and documentation_required are semicolon-separated lists
    
    Usage:
    >>> client = PriorAuthorizationClient()
    >>> count = client.ingest_from_csv('prior_auth_requirements.csv')
    >>> print(f"Ingested {count} PA requirements")
    """)


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("Phase 6 Administrative/Financial Data Ingestion Demo")
    print("=" * 80)
    
    try:
        demo_single_drug_ingestion()
        demo_batch_ingestion()
        demo_billing_code_ingestion()
        demo_insurance_plan_ingestion()
        demo_prior_auth_ingestion()
        demo_complete_integration()
        demo_csv_ingestion_example()
        
        print("\n\n" + "=" * 80)
        print("✅ ALL DEMOS COMPLETED SUCCESSFULLY!")
        print("=" * 80)
        print("\nNext Steps:")
        print("1. Implement CSV file ingestion with real data files")
        print("2. Connect to government scheme APIs (when available)")
        print("3. Set up periodic updates for formulary changes")
        print("4. Integrate with graph database for storage")
        print("5. Build query APIs for clinical decision support")
        print("=" * 80)
    
    except Exception as e:
        print(f"\n❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()
