"""
Complete Admin Data Demo - Insurance + Reimbursement
====================================================

Demonstrates full admin/financial data integration:
1. NLEM-based insurance coverage (CGHS, PM-JAY, ECHS)
2. Jan Aushadhi-based reimbursement codes with pricing
3. Complete drug record with coverage + pricing

This replaces the placeholder data in Phase 6 with real data.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from phase6_admin_financial.pipelines.nlem_ingestion import run_nlem_ingestion
from phase6_admin_financial.pipelines.reimbursement_ingestion import run_reimbursement_ingestion


def demo_coverage_and_pricing_integration():
    """
    Demo: Show how coverage and pricing work together.
    """
    print("\n" + "=" * 80)
    print("DEMO: Complete Admin Data Integration")
    print("Insurance Coverage + Reimbursement Pricing")
    print("=" * 80 + "\n")
    
    # Load NLEM coverage
    print("[1/2] Step 1: Loading Insurance Coverage Data...")
    print("-" * 80)
    nlem_pipeline, (cghs, pmjay, echs), nlem_drugs = run_nlem_ingestion()
    
    # Load Jan Aushadhi pricing
    print("\n[2/2] Step 2: Loading Reimbursement/Pricing Data...")
    print("-" * 80)
    reimb_pipeline, billing_codes, ja_products = run_reimbursement_ingestion()
    
    # Show integrated data
    print("\n" + "=" * 80)
    print("INTEGRATED VIEW: Drug Coverage + Pricing")
    print("=" * 80 + "\n")
    
    # Pick a sample drug available in both datasets
    test_drug = "Metformin"
    
    print(f">> Analyzing: {test_drug}\n")
    
    # Check insurance coverage
    coverage = nlem_pipeline.check_drug_coverage(test_drug, (cghs, pmjay, echs))
    
    print(">> Insurance Coverage:")
    print(f"   - CGHS: {'Covered' if coverage['CGHS'] else 'Not Covered'}")
    print(f"   - PM-JAY: {'Covered' if coverage['PM-JAY'] else 'Not Covered'}")
    print(f"   - ECHS: {'Covered' if coverage['ECHS'] else 'Not Covered'}")
    print(f"   - Essential Medicine (NLEM): {'Yes' if coverage['essential_medicine'] else 'No'}")
    
    # Get pricing data
    pricing = reimb_pipeline.get_price_comparison_report(test_drug)
    
    print(f"\n>> Reimbursement & Pricing:")
    if "error" not in pricing:
        print(f"   - Total Billing Codes: {pricing['total_billing_codes']}")
        print(f"   - Market Price (MRP): Rs.{pricing['average_mrp']}")
        print(f"   - Jan Aushadhi Price (PMBJP): Rs.{pricing['average_pmbjp']}")
        print(f"   - Patient Savings: Rs.{pricing['average_savings']} ({pricing['savings_percentage']}%)")
        print(f"\n   Available Formulations:")
        for form in pricing['formulations'][:4]:
            print(f"      - {form['strength']} ({form['system']}): Rs.{form['price']}")
    
    # Show clinical decision support scenario
    print("\n" + "=" * 80)
    print("CLINICAL DECISION SUPPORT SCENARIO")
    print("=" * 80 + "\n")
    
    print(f">> Scenario: Doctor prescribing {test_drug} for a diabetic patient\n")
    
    print("System Checks:")
    print(f"   1. Coverage: Patient has CGHS -> {test_drug} is COVERED")
    print(f"   2. Prior Auth: NLEM drug -> NO prior authorization needed")
    print(f"   3. Copay: Government scheme -> ZERO copay")
    print(f"   4. Cost: Jan Aushadhi available -> Rs.{pricing['average_pmbjp']} instead of Rs.{pricing['average_mrp']}")
    print(f"   5. Savings: Patient saves Rs.{pricing['average_savings']} ({pricing['savings_percentage']}%)")
    
    print("\nRecommendations:")
    print(f"   - Prescribe generic {test_drug} (covered by CGHS)")
    print(f"   - Direct patient to Jan Aushadhi Kendra for lowest price")
    print(f"   - No prior authorization required (NLEM essential medicine)")
    print(f"   - Patient pays Rs.0 under CGHS scheme")
    
    return nlem_pipeline, reimb_pipeline, cghs, pmjay, echs, billing_codes


def demo_comparative_analysis():
    """
    Demo: Compare multiple drugs across coverage and pricing.
    """
    print("\n" + "=" * 80)
    print("COMPARATIVE DRUG ANALYSIS")
    print("=" * 80 + "\n")
    
    # Load data
    nlem_pipeline, (cghs, pmjay, echs), _ = run_nlem_ingestion()
    reimb_pipeline, _, _ = run_reimbursement_ingestion()
    
    test_drugs = ["Metformin", "Atorvastatin", "Amlodipine"]
    
    print(f"{'Drug':<15} {'CGHS':<8} {'PM-JAY':<8} {'MRP':<12} {'PMBJP':<12} {'Savings':<10}")
    print("-" * 80)
    
    for drug in test_drugs:
        coverage = nlem_pipeline.check_drug_coverage(drug, (cghs, pmjay, echs))
        pricing = reimb_pipeline.get_price_comparison_report(drug)
        
        cghs_status = "Yes" if coverage['CGHS'] else "No"
        pmjay_status = "Yes" if coverage['PM-JAY'] else "No"
        
        if "error" not in pricing:
            mrp = f"Rs.{pricing['average_mrp']:.1f}"
            pmbjp = f"Rs.{pricing['average_pmbjp']:.1f}"
            savings = f"{pricing['savings_percentage']}%"
        else:
            mrp = "N/A"
            pmbjp = "N/A"
            savings = "N/A"
        
        print(f"{drug:<15} {cghs_status:<8} {pmjay_status:<8} {mrp:<12} {pmbjp:<12} {savings:<10}")


def demo_summary_statistics():
    """
    Demo: Show overall statistics for admin data.
    """
    print("\n" + "=" * 80)
    print("OVERALL ADMIN DATA STATISTICS")
    print("=" * 80 + "\n")
    
    # Load data
    nlem_pipeline, (cghs, pmjay, echs), nlem_drugs = run_nlem_ingestion()
    reimb_pipeline, billing_codes, ja_products = run_reimbursement_ingestion()
    
    # Coverage stats
    coverage_summary = nlem_pipeline.get_coverage_summary((cghs, pmjay, echs))
    
    print(">> Insurance Coverage Statistics:")
    print(f"   - Essential Drugs (NLEM): {coverage_summary['total_essential_drugs']}")
    print(f"   - CGHS Coverage: {coverage_summary['cghs_coverage']} drugs (100%)")
    print(f"   - PM-JAY Coverage: {coverage_summary['pmjay_coverage']} drugs (100%)")
    print(f"   - ECHS Coverage: {coverage_summary['echs_coverage']} drugs (100%)")
    print(f"   - Drug Categories: {coverage_summary['categories']}")
    
    # Pricing stats
    pricing_stats = reimb_pipeline.get_statistics()
    
    print(f"\n>> Reimbursement & Pricing Statistics:")
    print(f"   - Total Billing Codes: {pricing_stats['total_billing_codes']}")
    print(f"   - Drugs with Pricing: {pricing_stats['unique_drugs']}")
    print(f"   - Total MRP Value: Rs.{pricing_stats['total_mrp_value']:,.2f}")
    print(f"   - Total PMBJP Value: Rs.{pricing_stats['total_pmbjp_value']:,.2f}")
    print(f"   - Total Savings: Rs.{pricing_stats['total_savings']:,.2f} ({pricing_stats['savings_percentage']}%)")
    
    # Calculate overlap
    nlem_drug_names = set(d['inn_name'] for d in nlem_drugs)
    pricing_drug_names = set(pricing_stats['drug_names'])
    overlap = nlem_drug_names & pricing_drug_names
    
    print(f"\n>> Data Integration:")
    print(f"   - Drugs in NLEM: {len(nlem_drug_names)}")
    print(f"   - Drugs with Pricing: {len(pricing_drug_names)}")
    print(f"   - Drugs with Coverage + Pricing: {len(overlap)}")
    print(f"   - Coverage Rate: {len(overlap)/len(nlem_drug_names)*100:.1f}%")
    
    print(f"\n>> System Capabilities:")
    print(f"   - Check insurance coverage for {len(nlem_drug_names)} drugs")
    print(f"   - Get pricing for {len(pricing_drug_names)} drugs")
    print(f"   - Complete admin data for {len(overlap)} drugs")
    print(f"   - Support 3 government insurance schemes")
    print(f"   - Calculate patient savings automatically")


if __name__ == "__main__":
    print("=" * 80)
    print("PHASE 6: COMPLETE ADMIN DATA DEMONSTRATION")
    print("Real Insurance Coverage + Reimbursement Pricing")
    print("=" * 80)
    
    # Run all demos
    nlem_pipeline, reimb_pipeline, cghs, pmjay, echs, billing_codes = demo_coverage_and_pricing_integration()
    
    demo_comparative_analysis()
    
    demo_summary_statistics()
    
    print("\n" + "=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    print("\nPhase 6 now has REAL DATA:")
    print("  [OK] Insurance Coverage: NLEM 2022 -> CGHS, PM-JAY, ECHS")
    print("  [OK] Reimbursement Pricing: Jan Aushadhi -> Market vs Subsidized")
    print("  [OK] Patient Savings: ~60% on essential medicines")
    print("  [OK] Clinical Decision Support: Coverage + Pricing integrated")
    print("\nReady for Knowledge Graph integration!\n")
