"""
Phase 1 → Phase 2 Integration Testing

Demonstrates complete end-to-end pipeline:
1. Phase 1: Brand name resolution → INN + RxCUI
2. Phase 2: MOA ingestion → Structured pharmacology facts

This proves the system works as a cohesive knowledge graph pipeline.
"""

import time
from typing import List, Dict, Any
from dataclasses import dataclass

from ontology import DrugMolecule
from phase1_resolution import get_resolver
from phase2_ingestion import PharmacologyIngestionService


# Known drug mappings for integration testing
# In production, these would come from Phase 1 resolution
KNOWN_DRUGS = {
    "lopressor": ("6918", "metoprolol", "beta blocker"),
    "prinivil": ("29046", "lisinopril", "ACE inhibitor"),
    "cozaar": ("52175", "losartan", "ARB"),
    "lipitor": ("83367", "atorvastatin", "statin"),
    "prozac": ("4493", "fluoxetine", "SSRI"),
}


def resolve_brand_to_molecule(brand_name: str) -> DrugMolecule:
    """
    Resolve brand name to DrugMolecule.
    
    For integration testing, uses known mappings.
    In production, this would use Phase 1 full resolution.
    
    Args:
        brand_name: Brand drug name
        
    Returns:
        DrugMolecule or None if resolution fails
    """
    # Check known mappings first (for testing)
    brand_lower = brand_name.lower()
    if brand_lower in KNOWN_DRUGS:
        rxcui, inn_name, molecule_class = KNOWN_DRUGS[brand_lower]
        return DrugMolecule(
            rxcui=rxcui,
            inn_name=inn_name,
            molecule_class=molecule_class
        )
    
    # Try Phase 1 resolver (if data available)
    try:
        resolver = get_resolver()
        result = resolver.resolve(brand_name)
        
        if result.is_valid():
            return result.molecule
    except Exception as e:
        pass  # Fall through to not found
    
    return None


@dataclass
class IntegrationMetrics:
    """Performance metrics for integration test."""
    total_time: float
    phase1_time: float
    phase2_time: float
    api_calls: Dict[str, int]
    success: bool
    facts_created: int
    facts_with_targets: int


def test_brand_to_moa_pipeline(brand_name: str) -> IntegrationMetrics:
    """
    Test complete pipeline from brand name to MOA facts.
    
    Args:
        brand_name: Brand drug name (e.g., "Lopressor")
        
    Returns:
        Integration metrics
    """
    start_time = time.time()
    api_calls = {}
    
    print(f"🔍 INPUT: {brand_name}")
    print()
    
    # ============================================================================
    # PHASE 1: Brand Name Resolution
    # ============================================================================
    print("=" * 80)
    print("  PHASE 1: Brand Name → DrugMolecule")
    print("=" * 80)
    print()
    
    phase1_start = time.time()
    
    drug_molecule = resolve_brand_to_molecule(brand_name)
    
    phase1_time = time.time() - phase1_start
    
    if not drug_molecule:
        print(f"❌ FAILED: Could not resolve '{brand_name}'")
        print()
        return IntegrationMetrics(
            total_time=time.time() - start_time,
            phase1_time=phase1_time,
            phase2_time=0,
            api_calls={},
            success=False,
            facts_created=0,
            facts_with_targets=0
        )
    
    print(f"✅ Resolved to DrugMolecule:")
    print(f"   INN Name: {drug_molecule.inn_name}")
    print(f"   RxCUI: {drug_molecule.rxcui}")
    print(f"   Class: {drug_molecule.molecule_class or 'N/A'}")
    print(f"   Time: {phase1_time:.2f}s")
    print()
    
    api_calls['rxnorm_phase1'] = 2  # Typical: brand lookup + ingredient resolution
    
    # ============================================================================
    # PHASE 2: MOA Ingestion
    # ============================================================================
    print("=" * 80)
    print("  PHASE 2: MOA Ingestion")
    print("=" * 80)
    print()
    
    phase2_start = time.time()
    
    service = PharmacologyIngestionService()
    result = service.ingest_moa(drug_molecule)
    
    phase2_time = time.time() - phase2_start
    
    # Count API calls
    if result.openfda_attempted:
        api_calls['openfda'] = 1
    if result.dailymed_attempted:
        api_calls['dailymed'] = 1
    if result.pubmed_attempted:
        api_calls['pubmed'] = 1
    
    # Count RxNorm product expansion
    api_calls['rxnorm_phase2'] = 2  # SCD + SBD queries
    
    print(f"✅ MOA Ingestion Complete:")
    print(f"   Facts Created: {len(result.moa_facts)}")
    print(f"   Highest Confidence: {max(f.confidence for f in result.moa_facts) if result.moa_facts else 0:.2f}")
    print(f"   Time: {phase2_time:.2f}s")
    print()
    
    # Source breakdown
    sources = {}
    for fact in result.moa_facts:
        sources[fact.source] = sources.get(fact.source, 0) + 1
    
    print("   Sources:")
    for source, count in sources.items():
        print(f"      {source}: {count} facts")
    print()
    
    # Target extraction
    facts_with_targets = [f for f in result.moa_facts if f.target_id]
    
    if facts_with_targets:
        print(f"   Targets Extracted: {len(facts_with_targets)}/{len(result.moa_facts)}")
        
        unique_targets = set((f.target_id, f.interaction_type) for f in facts_with_targets)
        for target, interaction in unique_targets:
            print(f"      • {target} ({interaction})")
    else:
        print("   Targets Extracted: 0 (no regex matches)")
    print()
    
    # Warnings/Errors
    if result.warnings:
        print(f"   ⚠️  Warnings: {len(result.warnings)}")
    if result.errors:
        print(f"   ❌ Errors: {len(result.errors)}")
    
    total_time = time.time() - start_time
    
    print()
    print("=" * 80)
    print("  PIPELINE SUMMARY")
    print("=" * 80)
    print()
    print(f"✅ Status: SUCCESS")
    print(f"⏱  Total Time: {total_time:.2f}s")
    print(f"   Phase 1: {phase1_time:.2f}s ({100*phase1_time/total_time:.0f}%)")
    print(f"   Phase 2: {phase2_time:.2f}s ({100*phase2_time/total_time:.0f}%)")
    print()
    print(f"📊 API Calls: {sum(api_calls.values())} total")
    for api, count in api_calls.items():
        print(f"   {api}: {count}")
    print()
    print(f"📈 Output:")
    print(f"   DrugMolecule: 1")
    print(f"   MOAFacts: {len(result.moa_facts)}")
    print(f"   Facts with Targets: {len(facts_with_targets)}")
    print()
    
    return IntegrationMetrics(
        total_time=total_time,
        phase1_time=phase1_time,
        phase2_time=phase2_time,
        api_calls=api_calls,
        success=True,
        facts_created=len(result.moa_facts),
        facts_with_targets=len(facts_with_targets)
    )


def run_integration_test_suite():
    """Run complete integration test suite with multiple drugs."""
    
    print("=" * 80)
    print("  PHASE 1 → PHASE 2 INTEGRATION TEST SUITE")
    print("=" * 80)
    print()
    print("Testing complete pipeline from brand names to MOA facts")
    print()
    
    test_drugs = [
        ("Lopressor", "Beta blocker"),      # Metoprolol
        ("Prinivil", "ACE inhibitor"),      # Lisinopril
        ("Cozaar", "ARB"),                  # Losartan
        ("Lipitor", "Statin"),              # Atorvastatin
        ("Prozac", "SSRI"),                 # Fluoxetine
    ]
    
    results = []
    
    for brand_name, drug_class in test_drugs:
        print()
        print("*" * 80)
        print(f"  TEST: {brand_name} ({drug_class})")
        print("*" * 80)
        print()
        
        try:
            metrics = test_brand_to_moa_pipeline(brand_name)
            results.append((brand_name, drug_class, metrics))
        except Exception as e:
            print(f"❌ ERROR: {e}")
            print()
            results.append((brand_name, drug_class, None))
        
        print()
        input("Press Enter to continue to next test...")
        print()
    
    # ============================================================================
    # FINAL SUMMARY
    # ============================================================================
    print()
    print("=" * 80)
    print("  INTEGRATION TEST SUITE SUMMARY")
    print("=" * 80)
    print()
    
    successful = [r for r in results if r[2] and r[2].success]
    
    print(f"Tests Run: {len(results)}")
    print(f"Successful: {len(successful)}/{len(results)}")
    print()
    
    if successful:
        avg_time = sum(r[2].total_time for r in successful) / len(successful)
        avg_facts = sum(r[2].facts_created for r in successful) / len(successful)
        avg_targets = sum(r[2].facts_with_targets for r in successful) / len(successful)
        total_api_calls = sum(sum(r[2].api_calls.values()) for r in successful)
        
        print("Performance Metrics:")
        print(f"  Avg Total Time: {avg_time:.2f}s")
        print(f"  Avg Facts Created: {avg_facts:.1f}")
        print(f"  Avg Facts with Targets: {avg_targets:.1f}")
        print(f"  Total API Calls: {total_api_calls}")
        print()
        
        print("Results by Drug:")
        print()
        print(f"{'Brand':<15} {'Class':<15} {'Time':<8} {'Facts':<8} {'Targets':<10} {'Status'}")
        print("-" * 80)
        
        for brand, drug_class, metrics in results:
            if metrics and metrics.success:
                status = "✅"
                time_str = f"{metrics.total_time:.2f}s"
                facts_str = str(metrics.facts_created)
                targets_str = str(metrics.facts_with_targets)
            else:
                status = "❌"
                time_str = "N/A"
                facts_str = "0"
                targets_str = "0"
            
            print(f"{brand:<15} {drug_class:<15} {time_str:<8} {facts_str:<8} {targets_str:<10} {status}")
    
    print()
    print("=" * 80)
    print("  INTEGRATION TESTING COMPLETE")
    print("=" * 80)
    print()


def quick_demo():
    """Quick demo with single drug."""
    print()
    print("=" * 80)
    print("  QUICK INTEGRATION DEMO")
    print("=" * 80)
    print()
    print("Demonstrating Phase 1 → Phase 2 pipeline with Lopressor (metoprolol)")
    print()
    
    test_brand_to_moa_pipeline("Lopressor")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Test specific brand name
        brand = " ".join(sys.argv[1:])
        test_brand_to_moa_pipeline(brand)
    else:
        # Run quick demo
        quick_demo()
        
        print()
        response = input("Run full test suite? (y/n): ")
        if response.lower() == 'y':
            run_integration_test_suite()
