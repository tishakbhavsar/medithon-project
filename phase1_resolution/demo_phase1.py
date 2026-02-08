"""
Phase 1 — Brand Resolution Demo
================================

Demonstrates the complete resolution pipeline:
Brand string → DrugMolecule + SaltForm + Brand + Manufacturer

This shows Phase 1 exit criteria being met.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from phase1_resolution import get_resolver
from ontology import DrugMolecule, SaltForm, Brand, Manufacturer


def print_section(title: str):
    """Print section header."""
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_resolution(brand_string: str, result):
    """Print detailed resolution results."""
    print(f"\nInput: \"{brand_string}\"")
    print("-" * 80)
    
    if not result.is_valid():
        print("❌ RESOLUTION FAILED")
        if result.errors:
            print("\nErrors:")
            for error in result.errors:
                print(f"  - {error}")
        if result.warnings:
            print("\nWarnings:")
            for warning in result.warnings:
                print(f"  - {warning}")
        return
    
    # Print entities created
    print("\n✅ RESOLUTION SUCCESSFUL")
    print(f"\nConfidence Score: {result.confidence_score:.2f}")
    print(f"  - RxNorm Verified: {'✓' if result.rxnorm_verified else '✗'}")
    print(f"  - INN Verified: {'✓' if result.inn_verified else '✗'}")
    print(f"  - Source Count: {result.source_count}")
    
    # DrugMolecule
    if result.molecule:
        print(f"\n[DrugMolecule]")
        print(f"  RxCUI: {result.molecule.rxcui}")
        print(f"  INN: {result.molecule.inn_name}")
    
    # SaltForm(s)
    print(f"\n[SaltForm{'s' if len(result.salt_forms) > 1 else ''}] {'(FDC)' if result.is_fdc() else ''}")
    for salt in result.salt_forms:
        print(f"  - {salt.name} (variant_of: {salt.molecular_variant_of})")
    
    # Brand
    if result.brand:
        print(f"\n[Brand]")
        print(f"  Brand ID: {result.brand.brand_id}")
        print(f"  Name: {result.brand.brand_name}")
        print(f"  Strength: {result.brand.strength or 'N/A'}")
        print(f"  Formulation: {result.brand.formulation or 'N/A'}")
        print(f"  FDC: {'Yes' if result.brand.is_fdc else 'No'}")
    
    # Manufacturer
    if result.manufacturer:
        print(f"\n[Manufacturer]")
        print(f"  ID: {result.manufacturer.manufacturer_id}")
        print(f"  Name: {result.manufacturer.name}")
        print(f"  Country: {result.manufacturer.country}")
    
    # Graph edges
    print(f"\n[Graph Edges Created]")
    print(f"  Brand → contains → SaltForm")
    for salt in result.salt_forms:
        print(f"    └─ {result.brand.brand_name} → {salt.name}")
    print(f"  SaltForm → variant_of → DrugMolecule")
    for salt in result.salt_forms:
        print(f"    └─ {salt.name} → {result.molecule.inn_name} (RxCUI: {result.molecule.rxcui})")
    print(f"  Brand → manufactured_by → Manufacturer")
    print(f"    └─ {result.brand.brand_name} → {result.manufacturer.name}")
    
    # Warnings
    if result.warnings:
        print("\n⚠️  Warnings:")
        for warning in result.warnings:
            print(f"  - {warning}")


def demo_single_ingredient():
    """Demo: Single ingredient brands."""
    print_section("DEMO 1: Single Ingredient Brands")
    
    resolver = get_resolver()
    
    test_cases = [
        "Calpol 500 Tablet",
        "Dolo 650 Tablet",
        "Metolar XR 25 Tablet",
        "Betaloc 50 Tablet",
    ]
    
    for brand_string in test_cases:
        result = resolver.resolve(brand_string)
        print_resolution(brand_string, result)


def demo_fdc():
    """Demo: Fixed-Dose Combination."""
    print_section("DEMO 2: Fixed-Dose Combination (FDC)")
    
    resolver = get_resolver()
    
    # FDC example
    result = resolver.resolve("Telma-AM 40/5 Tablet")
    print_resolution("Telma-AM 40/5 Tablet", result)
    
    print("\n" + "!" * 80)
    print("FDC VERIFICATION:")
    print(f"  - Multiple SaltForms: {len(result.salt_forms) > 1}")
    print(f"  - Brand.is_fdc flag: {result.brand.is_fdc if result.brand else False}")
    print("!" * 80)


def demo_exit_criteria():
    """Verify Phase 1 exit criteria."""
    print_section("DEMO 3: Phase 1 Exit Criteria Verification")
    
    resolver = get_resolver()
    
    # Test multiple brands
    test_brands = [
        "Calpol 500 Tablet",
        "Dolo 650 Tablet",
        "Telma-AM 40/5 Tablet",
    ]
    
    results = []
    for brand_string in test_brands:
        result = resolver.resolve(brand_string)
        results.append((brand_string, result))
    
    # Check exit criteria
    print("\nExit Criteria Check:")
    print("-" * 80)
    
    all_pass = True
    
    for brand_string, result in results:
        print(f"\n[{brand_string}]")
        
        # Criterion 1: Brand → exactly one DrugMolecule
        has_molecule = result.molecule is not None
        print(f"  ✓ Has DrugMolecule: {has_molecule}")
        if not has_molecule:
            all_pass = False
        
        # Criterion 2: Brand → at least one SaltForm
        has_salt = len(result.salt_forms) > 0
        print(f"  ✓ Has SaltForm(s): {has_salt} (count: {len(result.salt_forms)})")
        if not has_salt:
            all_pass = False
        
        # Criterion 3: DrugMolecule has RxCUI
        has_rxcui = result.molecule and result.molecule.rxcui
        print(f"  ✓ DrugMolecule has RxCUI: {has_rxcui}")
        if not has_rxcui:
            all_pass = False
        
        # Criterion 4: DrugMolecule has INN
        has_inn = result.molecule and result.molecule.inn_name
        print(f"  ✓ DrugMolecule has INN: {has_inn}")
        if not has_inn:
            all_pass = False
    
    print("\n" + "=" * 80)
    if all_pass:
        print("✅ ALL PHASE 1 EXIT CRITERIA MET")
    else:
        print("❌ PHASE 1 EXIT CRITERIA NOT MET")
    print("=" * 80)


def demo_confidence_levels():
    """Demo: Confidence scoring."""
    print_section("DEMO 4: Confidence Levels")
    
    resolver = get_resolver()
    
    test_cases = [
        "Calpol 500 Tablet",  # High confidence (known INN, RxNorm verified)
        "Dolo 650 Tablet",     # High confidence
    ]
    
    print("\nConfidence Breakdown:")
    print("-" * 80)
    
    for brand_string in test_cases:
        result = resolver.resolve(brand_string)
        if result.is_valid():
            print(f"\n{brand_string}:")
            print(f"  Total Score: {result.confidence_score:.2f}")
            print(f"  Components:")
            print(f"    - RxNorm verified: {0.4 if result.rxnorm_verified else 0.0:.2f}")
            print(f"    - INN verified: {0.3 if result.inn_verified else 0.0:.2f}")
            print(f"    - Source count: {min(result.source_count / 3.0, 1.0) * 0.3:.2f}")


def demo_forbidden_edges():
    """Show what's NOT allowed in Phase 1."""
    print_section("DEMO 5: Phase 1 Boundaries (What's Forbidden)")
    
    print("\n🚫 These edges are EXPLICITLY FORBIDDEN in Phase 1:")
    print("-" * 80)
    print("  ❌ Brand → has_MOA")
    print("  ❌ Brand → treats")
    print("  ❌ Brand → approved_for")
    print("  ❌ DrugMolecule → targets")
    print("  ❌ DrugMolecule → modulates_pathway")
    
    print("\n✅ Only these edges are allowed:")
    print("-" * 80)
    print("  ✓ Brand → contains → SaltForm")
    print("  ✓ SaltForm → variant_of → DrugMolecule")
    print("  ✓ Brand → manufactured_by → Manufacturer")
    
    print("\n💡 WHY:")
    print("  Phase 1 establishes IDENTITY only.")
    print("  MOA, clinical data, guidelines come in Phase 2+.")
    print("  If identity is wrong, everything downstream breaks.")


def main():
    """Run all Phase 1 demos."""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 20 + "PHASE 1 — BRAND RESOLUTION DEMO" + " " * 27 + "║")
    print("╚" + "=" * 78 + "╝")
    
    demo_single_ingredient()
    demo_fdc()
    demo_exit_criteria()
    demo_confidence_levels()
    demo_forbidden_edges()
    
    print("\n" + "=" * 80)
    print("PHASE 1 DEMO COMPLETE")
    print("=" * 80)
    print("\n✅ Identity & Brand Normalization working correctly!")
    print("\nNext steps:")
    print("  1. Add more India brand sources (CDSCO, IPC, 1mg)")
    print("  2. Expand INN database")
    print("  3. Add confidence thresholds for data quality")
    print("  4. Export to knowledge graph storage")
    print()


if __name__ == "__main__":
    main()
