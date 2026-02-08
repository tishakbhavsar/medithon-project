"""
Phase 3 Demo: Evidence & Trials Layer

Demonstrates the complete evidence gathering pipeline:
1. Search ClinicalTrials.gov for drug trials
2. Extract trial outcomes (measurements ONLY)
3. Search PubMed for RCTs and meta-analyses
4. Validate NO interpretations exist

Example usage:
    python demo_phase3_evidence.py
"""

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase3_evidence_trials import (
    TrialsIngestionService,
    ingest_drug,
    ingest_trial
)


def demo_basic_ingestion():
    """Demo: Basic drug trial ingestion"""
    print("\n" + "="*70)
    print("DEMO 1: Basic Ingestion for Metoprolol")
    print("="*70)
    
    # Ingest trials for metoprolol
    result = ingest_drug(
        drug_name="metoprolol",
        drug_rxcui="6918",  # RxCUI for metoprolol
        max_trials=10
    )
    
    # Show summary
    summary = result.summary()
    print("\nSummary:")
    print(json.dumps(summary, indent=2))
    
    # Show sample trial
    if result.trials:
        trial = result.trials[0]
        print(f"\nSample Trial:")
        print(f"  NCT ID: {trial.nct_id}")
        print(f"  Title: {trial.title[:80]}...")
        print(f"  Phase: {trial.phase}")
        print(f"  Status: {trial.status}")
        print(f"  Condition: {trial.condition}")
    
    # Show sample outcomes
    if result.outcomes:
        print(f"\nSample Outcomes (FACTS ONLY):")
        for outcome in result.outcomes[:3]:
            print(f"  Endpoint: {outcome.endpoint}")
            print(f"  Value: {outcome.value}")
            if outcome.p_value:
                print(f"  P-value: {outcome.p_value}")
            if outcome.confidence_interval:
                print(f"  CI: {outcome.confidence_interval}")
            print()
    
    # Show evidence statements
    if result.evidence_statements:
        print(f"\nEvidence Statements from PubMed:")
        for stmt in result.evidence_statements[:3]:
            print(f"  PMID: {stmt.source_id}")
            print(f"  Type: {stmt.source_type}")
            print(f"  Description: {stmt.description[:100]}...")
            print()
    
    return result


def demo_specific_trial():
    """Demo: Fetch a specific trial by NCT ID"""
    print("\n" + "="*70)
    print("DEMO 2: Specific Trial Fetch")
    print("="*70)
    
    # Fetch specific trial (example NCT ID)
    nct_id = "NCT02727855"  # Example trial ID
    trial = ingest_trial(nct_id)
    
    if trial:
        print(f"\nTrial Details:")
        print(f"  NCT ID: {trial.nct_id}")
        print(f"  Title: {trial.title}")
        print(f"  Phase: {trial.phase}")
        print(f"  Status: {trial.status}")
        print(f"  Population: {trial.population}")
        print(f"  Condition: {trial.condition}")
        
        # Show outcomes from metadata
        if 'outcomes' in trial.metadata and trial.metadata['outcomes']:
            print(f"\n  Outcomes:")
            for outcome in trial.metadata['outcomes'][:3]:
                print(f"    - {outcome.get('endpoint')}: {outcome.get('value')}")
    else:
        print(f"Trial {nct_id} not found or has no data")


def demo_validation():
    """Demo: Validate no interpretations"""
    print("\n" + "="*70)
    print("DEMO 3: Interpretation Validation")
    print("="*70)
    
    # Ingest data
    result = ingest_drug(
        drug_name="atenolol",
        drug_rxcui="1202",
        max_trials=5
    )
    
    # Validate
    service = TrialsIngestionService()
    violations = service.validate_no_interpretations(result)
    
    print("\nValidation Results:")
    total_violations = sum(len(v) for v in violations.values())
    
    if total_violations == 0:
        print("✅ PASSED: No interpretation violations found")
    else:
        print(f"❌ FAILED: Found {total_violations} violations")
        for entity_type, violation_list in violations.items():
            if violation_list:
                print(f"\n  {entity_type.upper()} violations:")
                for v in violation_list:
                    print(f"    - {v}")


def demo_comparison_allowed_vs_forbidden():
    """Demo: Show what is allowed vs forbidden"""
    print("\n" + "="*70)
    print("DEMO 4: Allowed vs Forbidden Content")
    print("="*70)
    
    print("\n✅ ALLOWED Content Examples:")
    allowed = [
        "Mean reduction in systolic BP: -12.4 mmHg (95% CI: -15.2 to -9.6)",
        "Primary endpoint: Change in HbA1c from baseline",
        "P-value: 0.023",
        "Sample size: 240 patients (120 per arm)",
        "Hazard ratio: 0.72 (95% CI: 0.58-0.89)"
    ]
    for example in allowed:
        print(f"  • {example}")
    
    print("\n❌ FORBIDDEN Content Examples:")
    forbidden = [
        "Drug A is better than Drug B",
        "Metoprolol is the preferred treatment",
        "Superior efficacy compared to placebo",
        "First-line therapy for hypertension",
        "More effective than atenolol"
    ]
    for example in forbidden:
        print(f"  • {example}")
    
    print("\nWhy the distinction?")
    print("  - ALLOWED: Objective measurements from trials")
    print("  - FORBIDDEN: Subjective interpretations or conclusions")
    print("  - Phase 3 stores ONLY facts, leaving interpretation to Phase 4")


def main():
    """Run all demos"""
    print("\n" + "="*70)
    print("PHASE 3: EVIDENCE & TRIALS LAYER DEMO")
    print("="*70)
    print("\nData Sources:")
    print("  1. ClinicalTrials.gov API v2")
    print("  2. PubMed Entrez API")
    print("\nPrinciple:")
    print("  ONLY facts (p-values, endpoints, measurements)")
    print("  NO interpretations or rankings")
    
    # Run demos
    try:
        demo_basic_ingestion()
        demo_specific_trial()
        demo_validation()
        demo_comparison_allowed_vs_forbidden()
        
        print("\n" + "="*70)
        print("DEMO COMPLETE")
        print("="*70)
        
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\n\nError during demo: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
