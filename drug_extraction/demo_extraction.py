"""
Drug Extraction Pipeline - Demo Examples
=========================================
Demonstrates the complete three-tier extraction workflow with real-world scenarios.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from drug_extraction.drug_extractor import DrugExtractor, DrugMention
from drug_extraction.rxnorm_client import RxNormClient


def example_1_basic_extraction():
    """
    Example 1: Basic extraction from a simple query
    """
    print("=" * 80)
    print("EXAMPLE 1: Basic Drug Extraction")
    print("=" * 80)
    
    query = "What is the MOA for Orencia IV?"
    print(f"\nUser Query: '{query}'\n")
    
    # Initialize extractor
    extractor = DrugExtractor()
    
    # Extract drug mentions
    mentions = extractor.extract_from_text(query)
    
    for mention in mentions:
        print(f"✓ Extracted: {mention.raw_mention}")
        print(f"  - Normalized: {mention.normalized_name}")
        print(f"  - Confidence: {mention.confidence_score:.2%}")
        print(f"  - Formulation: {mention.formulation_hint}")
        print(f"  - Entity Type: {mention.entity_label}")


def example_2_fuzzy_correction():
    """
    Example 2: Fuzzy matching corrects misspellings
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Fuzzy Matching (Handling Misspellings)")
    print("=" * 80)
    
    # HCP misspells the drug name
    queries = [
        "What's the dosing for Abaticept?",  # Missing 'e'
        "Can I use Remicad for Crohn's?",    # Missing 'e'
        "Is Hummira covered by insurance?"   # Extra 'm'
    ]
    
    extractor = DrugExtractor()
    
    for query in queries:
        print(f"\nUser Query: '{query}'")
        mentions = extractor.extract_from_text(query)
        
        if mentions:
            m = mentions[0]
            print(f"  ✓ Raw: '{m.raw_mention}' → Corrected: '{m.normalized_name}' (confidence: {m.confidence_score:.0%})")
        else:
            print("  ✗ No drug detected")


def example_3_complete_pipeline():
    """
    Example 3: Complete pipeline with RxNorm normalization
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Complete Three-Tier Pipeline")
    print("=" * 80)
    
    query = "Patient starting on Orencia for RA, any reimbursement issues?"
    print(f"\nUser Query: '{query}'\n")
    
    # Tier 1 & 2: Extract and fuzzy match
    extractor = DrugExtractor()
    mentions = extractor.extract_from_text(query)
    
    if not mentions:
        print("No drugs detected.")
        return
    
    mention = mentions[0]
    print(f"[Tier 1] Neural Extraction: '{mention.raw_mention}'")
    print(f"[Tier 2] Fuzzy Matching: '{mention.normalized_name}' (confidence: {mention.confidence_score:.0%})")
    
    # Tier 3: RxNorm normalization
    print(f"\n[Tier 3] RxNorm Normalization:")
    rxnorm_client = RxNormClient()
    normalized = rxnorm_client.normalize_drug(mention.normalized_name)
    
    if normalized:
        print(f"  - RxCUI: {normalized.rxcui}")
        print(f"  - Official Name: {normalized.normalized_name}")
        print(f"  - Brand Name: {normalized.brand_name or 'N/A'}")
        print(f"  - Generic Name: {normalized.generic_name or 'N/A'}")
        print(f"  - Ingredients: {', '.join(normalized.ingredients) or 'N/A'}")
        
        # Get NDC codes for billing
        ndc_codes = rxnorm_client.get_ndc_codes(normalized.rxcui)
        if ndc_codes:
            print(f"  - NDC Codes (first 3): {', '.join(ndc_codes[:3])}")
    else:
        print("  Could not normalize via RxNorm API")


def example_4_batch_processing():
    """
    Example 4: Batch processing multiple queries
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Batch Processing")
    print("=" * 80)
    
    queries = [
        "What's the coverage for Humira subcutaneous?",
        "Can we switch from Remicade to biosimilar?",
        "Keytruda vs Opdivo for NSCLC?",
        "Dupixent prior auth requirements?"
    ]
    
    print(f"\nProcessing {len(queries)} queries in batch...\n")
    
    extractor = DrugExtractor()
    all_mentions = extractor.batch_extract(queries)
    
    for i, (query, mentions) in enumerate(zip(queries, all_mentions), 1):
        print(f"{i}. '{query}'")
        if mentions:
            for m in mentions:
                print(f"   → {m.normalized_name} (confidence: {m.confidence_score:.0%})")
        else:
            print("   → No drugs detected")


def example_5_formulation_detection():
    """
    Example 5: Detecting formulation clues for Part B vs Part D classification
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 5: Formulation Detection (Part B/D Classification)")
    print("=" * 80)
    
    queries = [
        "Remicade IV infusion in clinic",           # Part B (IV in clinic)
        "Patient picks up Humira injection at pharmacy",  # Part D (self-admin)
        "Rituxan intravenous for lymphoma",         # Part B
        "Oral methotrexate weekly"                  # Part D (oral)
    ]
    
    extractor = DrugExtractor()
    
    for query in queries:
        print(f"\nQuery: '{query}'")
        mentions = extractor.extract_from_text(query)
        
        if mentions:
            m = mentions[0]
            formulation = m.formulation_hint or "Not detected"
            
            # Infer Medicare Part
            if formulation in ['IV', 'IM', 'SC'] and 'clinic' in query.lower():
                part = "Part B (Medical Benefit)"
            elif formulation in ['PO', 'oral'] or 'pharmacy' in query.lower():
                part = "Part D (Prescription Drug)"
            else:
                part = "Requires additional context"
            
            print(f"  Drug: {m.normalized_name}")
            print(f"  Formulation: {formulation}")
            print(f"  Likely Coverage: {part}")


def example_6_structured_output():
    """
    Example 6: Export structured data for downstream pipeline
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 6: Structured Output for Pipeline Integration")
    print("=" * 80)
    
    query = "Starting patient on Orencia IV for RA"
    
    extractor = DrugExtractor()
    rxnorm_client = RxNormClient()
    
    # Extract
    mentions = extractor.extract_from_text(query)
    
    if not mentions:
        return
    
    mention = mentions[0]
    
    # Normalize
    normalized = rxnorm_client.normalize_drug(mention.normalized_name)
    
    # Create structured record
    if normalized:
        structured_data = {
            "raw_mention": mention.raw_mention,
            "normalized_name": normalized.normalized_name,
            "rxcui": normalized.rxcui,
            "formulation_hint": mention.formulation_hint,
            "brand_status": "Brand" if normalized.brand_name else "Generic",
            "generic_name": normalized.generic_name,
            "brand_name": normalized.brand_name,
            "ingredients": normalized.ingredients
        }
        
        print("\nStructured Output (JSON-ready):")
        print("-" * 40)
        import json
        print(json.dumps(structured_data, indent=2))
        
        print("\n\n✓ This record can now trigger:")
        print("  1. Clinical pipeline → Fetch MOA, dosing, contraindications")
        print("  2. Financial pipeline → Check reimbursement, prior auth")
        print("  3. Regulatory pipeline → FDA status, black box warnings")


def run_all_examples():
    """Run all demonstration examples."""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 78 + "║")
    print("║" + "  Drug Name Extraction Pipeline - Demonstration Suite".center(78) + "║")
    print("║" + "  Three-Tier Strategy: NER → Fuzzy Match → RxNorm".center(78) + "║")
    print("║" + " " * 78 + "║")
    print("╚" + "=" * 78 + "╝")
    
    try:
        example_1_basic_extraction()
        example_2_fuzzy_correction()
        example_3_complete_pipeline()
        example_4_batch_processing()
        example_5_formulation_detection()
        example_6_structured_output()
        
        print("\n" + "=" * 80)
        print("✓ All examples completed successfully!")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n✗ Error during execution: {e}")
        print("\nNote: Make sure you have installed all dependencies:")
        print("  pip install -r requirements.txt")
        print("  pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_core_sci_sm-0.5.1.tar.gz")


if __name__ == "__main__":
    run_all_examples()
