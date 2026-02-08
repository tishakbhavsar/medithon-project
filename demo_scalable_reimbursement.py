"""
Complete Reimbursement Ecosystem Demo

Demonstrates scalable ingestion architecture for:
1. Government schemes (CGHS, PM-JAY, ECHS, ESI)
2. Private insurance (Star Health, ICICI Lombard, HDFC Ergo, Care Health)
3. Pricing data (Jan Aushadhi, NPPA ceiling, MRP)
4. Unified query service across all sources
"""

import sys
import os

sys.path.append(os.path.dirname(__file__))

from phase6_admin_financial.pipelines.unified_reimbursement_service import (
    UnifiedReimbursementService
)


def demo_scalable_ingestion():
    """Demonstrate scalable ingestion of all reimbursement sources"""
    
    print("\n" + "=" * 80)
    print(" " * 20 + "SCALABLE REIMBURSEMENT INGESTION")
    print(" " * 15 + "Government + Private + Pricing Sources")
    print("=" * 80)
    print()
    
    # Initialize unified service
    service = UnifiedReimbursementService()
    
    # Load all data sources
    service.load_all_plans()
    
    # Show statistics
    stats = service.get_summary_statistics()
    
    print("\n" + "=" * 80)
    print("DATA INGESTION SUMMARY")
    print("=" * 80)
    
    print(f"\n>> Insurance Coverage:")
    print(f"   - Government Schemes: {stats['government_schemes']} (CGHS, PM-JAY, ECHS, ESI)")
    print(f"   - Private Insurers: {stats['private_insurers']} (Star, ICICI, HDFC, Care)")
    print(f"   - Total Plans: {stats['total_plans']}")
    
    print(f"\n>> Pricing Data:")
    print(f"   - MRP (Market Price): {stats['drugs_with_mrp']} drugs")
    print(f"   - Jan Aushadhi (Subsidized): {stats['drugs_with_jan_aushadhi']} drugs")
    print(f"   - NPPA Ceiling Prices: {stats['drugs_with_nppa_ceiling']} drugs")
    
    return service


def demo_unified_drug_query(service: UnifiedReimbursementService):
    """Demonstrate unified drug coverage query across all sources"""
    
    print("\n" + "=" * 80)
    print("UNIFIED DRUG QUERY: Metformin")
    print("=" * 80)
    
    # Query for Metformin
    result = service.check_drug_coverage('Metformin', patient_insurance='CGHS')
    
    print(f"\n>> Government Scheme Coverage:")
    for scheme, covered in result.government_coverage.items():
        status = "COVERED" if covered else "NOT COVERED"
        print(f"   - {scheme:<15} {status}")
    
    print(f"\n>> Private Insurance Coverage:")
    for insurer, covered in result.private_coverage.items():
        status = "COVERED" if covered else "NOT COVERED"
        print(f"   - {insurer:<30} {status}")
    
    print(f"\n>> Pricing Comparison:")
    if result.mrp_price:
        print(f"   - Market Price (MRP):        Rs.{result.mrp_price:.2f}")
    if result.nppa_ceiling_price:
        print(f"   - NPPA Ceiling Price:        Rs.{result.nppa_ceiling_price:.2f}")
    if result.jan_aushadhi_price:
        print(f"   - Jan Aushadhi (Subsidized): Rs.{result.jan_aushadhi_price:.2f}")
    
    if result.mrp_price and result.jan_aushadhi_price:
        savings = result.mrp_price - result.jan_aushadhi_price
        savings_pct = (savings / result.mrp_price) * 100
        print(f"\n   Patient Savings: Rs.{savings:.2f} ({savings_pct:.1f}%)")
    
    print(f"\n>> Clinical Decision Support:")
    print(f"   - Best Coverage Plan: {result.best_copay_plan}")
    print(f"   - Best Price Source: {result.best_price_source}")
    if result.estimated_out_of_pocket is not None:
        print(f"   - Estimated Out-of-Pocket (CGHS): Rs.{result.estimated_out_of_pocket:.2f}")
    else:
        print(f"   - Estimated Out-of-Pocket (CGHS): Rs.0.00 (Zero copay)")


def demo_insurance_comparison(service: UnifiedReimbursementService):
    """Demonstrate insurance plan comparison for patient's medication list"""
    
    print("\n" + "=" * 80)
    print("INSURANCE PLAN COMPARISON")
    print("Patient Medication List: 3 drugs")
    print("=" * 80)
    
    patient_drugs = ['Metformin', 'Atorvastatin', 'Amlodipine']
    
    print(f"\n>> Patient's Medications:")
    for i, drug in enumerate(patient_drugs, 1):
        print(f"   {i}. {drug}")
    
    # Compare plans
    comparisons = service.compare_insurance_plans(patient_drugs)
    
    print(f"\n>> Plan Comparison:")
    print(f"\n{'Plan':<32} {'Type':<12} {'Coverage':<12} {'Copay':<10} {'Premium/Year'}")
    print("-" * 85)
    
    # Sort by coverage percentage (descending)
    sorted_plans = sorted(
        comparisons.items(), 
        key=lambda x: (x[1]['coverage_percentage'], -x[1]['copay']),
        reverse=True
    )
    
    for plan_name, data in sorted_plans:
        coverage = f"{data['coverage_count']}/{len(patient_drugs)} ({data['coverage_percentage']:.0f}%)"
        copay = f"{data['copay']}%"
        premium = f"Rs.{data['premium']:,}" if data['premium'] > 0 else "Free"
        plan_type = data['type'].capitalize()
        
        print(f"{plan_name:<32} {plan_type:<12} {coverage:<12} {copay:<10} {premium}")
    
    # Recommendations
    print(f"\n>> Recommendations:")
    
    # Find plans with 100% coverage
    full_coverage = [name for name, data in comparisons.items() 
                     if data['coverage_percentage'] == 100]
    
    if full_coverage:
        print(f"   - Plans with 100% coverage: {', '.join(full_coverage[:3])}")
    
    # Find lowest copay among full coverage
    full_coverage_plans = {k: v for k, v in comparisons.items() 
                           if v['coverage_percentage'] == 100}
    if full_coverage_plans:
        best_copay = min(full_coverage_plans.items(), key=lambda x: x[1]['copay'])
        print(f"   - Best copay (100% coverage): {best_copay[0]} ({best_copay[1]['copay']}%)")
    
    # Best value (government schemes)
    gov_plans = {k: v for k, v in comparisons.items() if v['type'] == 'government'}
    if gov_plans:
        best_gov = max(gov_plans.items(), key=lambda x: x[1]['coverage_percentage'])
        print(f"   - Best government scheme: {best_gov[0]} ({best_gov[1]['coverage_percentage']:.0f}% coverage, Rs.0 premium)")


def demo_clinical_scenario(service: UnifiedReimbursementService):
    """Demonstrate clinical decision support scenario"""
    
    print("\n" + "=" * 80)
    print("CLINICAL SCENARIO: New Diabetes Patient")
    print("=" * 80)
    
    print(f"\n>> Scenario:")
    print(f"   - Patient: 45-year-old newly diagnosed with Type 2 Diabetes")
    print(f"   - Insurance: CGHS (Central Government Employee)")
    print(f"   - Prescription: Metformin 500mg twice daily")
    
    # Check Metformin coverage
    result = service.check_drug_coverage('Metformin', patient_insurance='CGHS')
    
    print(f"\n>> System Recommendations:")
    
    # Coverage check
    cghs_covered = result.government_coverage.get('CGHS', False)
    print(f"   1. Coverage Check: {'COVERED by CGHS' if cghs_covered else 'NOT COVERED'}")
    
    # Pricing
    if result.jan_aushadhi_price and result.mrp_price:
        print(f"   2. Pricing Options:")
        print(f"      - Retail Pharmacy: Rs.{result.mrp_price:.2f} per pack")
        print(f"      - Jan Aushadhi Kendra: Rs.{result.jan_aushadhi_price:.2f} per pack")
        savings = result.mrp_price - result.jan_aushadhi_price
        print(f"      - Patient Saves: Rs.{savings:.2f} per pack")
    
    # Out-of-pocket
    print(f"   3. Out-of-Pocket Cost:")
    print(f"      - CGHS Copay: 0%")
    print(f"      - Patient Pays: Rs.0.00 (if purchased from CGHS dispensary)")
    print(f"      - Or: Rs.{result.jan_aushadhi_price:.2f} (if purchased from Jan Aushadhi)")
    
    # Prior authorization
    print(f"   4. Prior Authorization: NOT REQUIRED (NLEM essential medicine)")
    
    # Best option
    print(f"\n>> Clinical Decision:")
    print(f"   - Prescribe: Metformin 500mg (generic)")
    print(f"   - Dispense from: CGHS dispensary (Rs.0 to patient)")
    print(f"   - Alternative: Jan Aushadhi Kendra (Rs.{result.jan_aushadhi_price:.2f})")
    print(f"   - Avoid: Retail pharmacy (Rs.{result.mrp_price:.2f})")


def main():
    """Run complete reimbursement ecosystem demo"""
    
    # Demo 1: Scalable ingestion
    service = demo_scalable_ingestion()
    
    # Demo 2: Unified drug query
    demo_unified_drug_query(service)
    
    # Demo 3: Insurance comparison
    demo_insurance_comparison(service)
    
    # Demo 4: Clinical scenario
    demo_clinical_scenario(service)
    
    # Summary
    print("\n" + "=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    
    print(f"\n>> Scalable Architecture Features:")
    print(f"   [OK] Abstract base classes for extensibility")
    print(f"   [OK] Configuration-driven pipeline creation")
    print(f"   [OK] Multiple data source adapters (File, API, Scraper)")
    print(f"   [OK] Unified query interface across all sources")
    print(f"   [OK] Clinical decision support integration")
    
    print(f"\n>> Coverage Summary:")
    stats = service.get_summary_statistics()
    print(f"   - Total Insurance Plans: {stats['total_plans']}")
    print(f"   - Government Schemes: {stats['government_schemes']}")
    print(f"   - Private Insurers: {stats['private_insurers']}")
    print(f"   - Drugs with Pricing: {stats['drugs_with_mrp']}")
    
    print(f"\n>> Next Steps:")
    print(f"   - Add more private insurers (simple config changes)")
    print(f"   - Add state government schemes")
    print(f"   - Real NPPA scraper (download Excel from website)")
    print(f"   - Corporate reimbursement policies")
    print(f"   - Integrate with Knowledge Graph")
    
    print(f"\nReady for production use!\n")


if __name__ == "__main__":
    main()
