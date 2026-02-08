"""
Clinical Data Integration Demo
===============================
Demonstrates integration between drug extraction and openFDA MOA retrieval.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from drug_extraction import DrugExtractor, RxNormClient
from Clinical_data.openfda_moa_extractor import OpenFDAMOAExtractor


def demo_complete_clinical_pipeline():
    """
    Demonstrate end-to-end pipeline:
    User Query → Drug Extraction → Normalization → Clinical Data Retrieval
    """
    print("=" * 80)
    print("COMPLETE CLINICAL PIPELINE DEMONSTRATION")
    print("=" * 80)
    
    # Sample HCP queries
    queries = [
        "What is the MOA for Humira?",
        "Can you explain how Keytruda works?",
        "Tell me about Lipitor's mechanism of action"
    ]
    
    # Initialize pipeline components
    drug_extractor = DrugExtractor()
    rxnorm_client = RxNormClient()
    moa_extractor = OpenFDAMOAExtractor()
    
    for i, query in enumerate(queries, 1):
        print(f"\n{'─' * 80}")
        print(f"Query #{i}: '{query}'")
        print('─' * 80)
        
        # Step 1: Extract drug name
        print("\n[Step 1] Extracting drug name...")
        drug_mentions = drug_extractor.extract_from_text(query)
        
        if not drug_mentions:
            print("  ✗ No drug detected in query")
            continue
        
        drug_mention = drug_mentions[0]
        print(f"  ✓ Detected: {drug_mention.normalized_name}")
        
        # Step 2: Normalize via RxNorm
        print("\n[Step 2] Normalizing via RxNorm...")
        normalized = rxnorm_client.normalize_drug(drug_mention.normalized_name)
        
        if normalized:
            print(f"  ✓ RxCUI: {normalized.rxcui}")
            print(f"    Brand: {normalized.brand_name or 'N/A'}")
            print(f"    Generic: {normalized.generic_name or 'N/A'}")
            search_name = normalized.brand_name or normalized.generic_name or drug_mention.normalized_name
        else:
            print(f"  ⚠ Using raw name: {drug_mention.normalized_name}")
            search_name = drug_mention.normalized_name
        
        # Step 3: Retrieve MOA from openFDA
        print("\n[Step 3] Retrieving MOA from openFDA...")
        moa = moa_extractor.get_moa(search_name)
        
        if moa:
            print(f"  ✓ Found MOA for: {moa.brand_name or moa.generic_name}")
            print(f"\n  Mechanism of Action:")
            print(f"  {'-' * 76}")
            
            # Display first 300 characters
            display_text = moa.get_summary(max_length=300)
            print(f"  {display_text}")
            
            if len(moa.moa_text) > 300:
                print(f"  ... (truncated, full text available)")
            
            print(f"  {'-' * 76}")
        else:
            print(f"  ✗ No MOA found in openFDA for: {search_name}")
    
    print("\n" + "=" * 80)
    print("✓ Demo completed")
    print("=" * 80)


def demo_search_variations():
    """
    Demonstrate that the system works with both brand and generic names.
    """
    print("\n" + "=" * 80)
    print("BRAND vs GENERIC NAME SEARCH")
    print("=" * 80)
    
    # Test pairs: (brand, generic)
    drug_pairs = [
        ("Humira", "Adalimumab"),
        ("Lipitor", "Atorvastatin"),
        ("Keytruda", "Pembrolizumab")
    ]
    
    moa_extractor = OpenFDAMOAExtractor()
    
    for brand, generic in drug_pairs:
        print(f"\n{'─' * 80}")
        print(f"Testing: {brand} (brand) vs {generic} (generic)")
        print('─' * 80)
        
        # Try brand name
        moa_brand = moa_extractor.get_moa(brand)
        print(f"\nBrand search ({brand}):")
        print(f"  Result: {'✓ Found' if moa_brand else '✗ Not found'}")
        
        # Try generic name
        moa_generic = moa_extractor.get_moa(generic)
        print(f"\nGeneric search ({generic}):")
        print(f"  Result: {'✓ Found' if moa_generic else '✗ Not found'}")
        
        # Show MOA if found
        if moa_brand or moa_generic:
            moa = moa_brand or moa_generic
            print(f"\nMOA Summary (first 200 chars):")
            print(f"  {moa.get_summary(max_length=200)}")


def demo_available_sections():
    """
    Show what other clinical data is available beyond MOA.
    """
    print("\n" + "=" * 80)
    print("AVAILABLE LABEL SECTIONS")
    print("=" * 80)
    
    moa_extractor = OpenFDAMOAExtractor()
    drug_name = "Humira"
    
    print(f"\nChecking available sections for: {drug_name}\n")
    
    sections = moa_extractor.get_available_sections(drug_name)
    
    if sections:
        print(f"Found {len(sections)} sections:")
        for section in sections:
            # Format section name
            formatted = section.replace('_', ' ').title()
            print(f"  ✓ {formatted}")
        
        print("\n" + "─" * 80)
        print("These sections can be retrieved using:")
        print("  label = moa_extractor.get_full_label('Humira')")
        print("  dosing = label['dosage_and_administration']")
    else:
        print(f"No sections found for {drug_name}")


if __name__ == "__main__":
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + "  Clinical Data Pipeline - Integration Demo".center(78) + "║")
    print("║" + "  Drug Extraction → RxNorm → openFDA".center(78) + "║")
    print("╚" + "=" * 78 + "╝")
    
    try:
        demo_complete_clinical_pipeline()
        demo_search_variations()
        demo_available_sections()
        
        print("\n" + "=" * 80)
        print("✓ All integration demos completed!")
        print("=" * 80)
        print("\nNote: Some drugs may not have MOA sections in openFDA.")
        print("This is expected and not an error.")
        
    except Exception as e:
        print(f"\n✗ Error during demo: {e}")
        import traceback
        traceback.print_exc()
