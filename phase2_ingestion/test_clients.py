"""
Phase 2 — Client Integration Tests
===================================

Tests all three MOA ingestion clients with real API calls.

Test drugs:
- Metoprolol (RxCUI: 6918) - Common beta-blocker, should have data in all sources
- Aspirin (RxCUI: 1191) - Well-documented, good test case
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ontology import DrugMolecule
from phase2_ingestion import (
    get_openfda_client,
    get_dailymed_client,
    get_pubmed_client,
    get_ingestion_service
)


def print_header(text: str):
    """Print formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80 + "\n")


def print_subheader(text: str):
    """Print formatted subsection header."""
    print("\n" + "-" * 80)
    print(f"  {text}")
    print("-" * 80)


def test_openfda_client():
    """Test OpenFDA client with real API."""
    print_header("TEST 1: OpenFDA Client")
    
    client = get_openfda_client()
    
    # Test with metoprolol RxCUI
    test_rxcui = "6918"
    test_drug = "metoprolol"
    
    print(f"Fetching openFDA labels for {test_drug} (RxCUI: {test_rxcui})...")
    
    try:
        labels = client.fetch_labels(test_rxcui)
        
        if labels:
            print(f"✅ SUCCESS: Found {len(labels)} label(s)")
            
            for i, label in enumerate(labels[:3], 1):  # Show first 3
                print(f"\n  Label {i}:")
                print(f"    SET ID: {label.set_id}")
                print(f"    Has MOA: {label.has_moa()}")
                
                if label.brand_name:
                    print(f"    Brand: {', '.join(label.brand_name[:3])}")
                
                if label.has_moa():
                    moa_text = label.get_moa_text()[:200]
                    print(f"    MOA Preview: {moa_text}...")
                
                if label.has_pharmacology():
                    print(f"    Has Pharmacology: ✓")
        else:
            print(f"⚠️  WARNING: No labels found for RxCUI {test_rxcui}")
            print("    This could mean:")
            print("    - RxCUI is for ingredient level (try brand-specific RxCUI)")
            print("    - No FDA labels available")
            print("    - API connectivity issue")
        
        return len(labels) > 0
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False


def test_dailymed_client():
    """Test DailyMed client with real API."""
    print_header("TEST 2: DailyMed Client")
    
    client = get_dailymed_client()
    
    # Test with metoprolol RxCUI
    test_rxcui = "6918"
    test_drug = "metoprolol"
    
    print(f"Fetching DailyMed SPLs for {test_drug} (RxCUI: {test_rxcui})...")
    
    try:
        spls = client.fetch_spl(test_rxcui)
        
        if spls:
            print(f"✅ SUCCESS: Found {len(spls)} SPL(s)")
            
            for i, spl in enumerate(spls[:3], 1):  # Show first 3
                print(f"\n  SPL {i}:")
                print(f"    SET ID: {spl.set_id}")
                print(f"    Title: {spl.title}")
                print(f"    Version: {spl.version}")
                
                # Try to fetch XML for first SPL
                if i == 1:
                    print(f"\n    Attempting XML fetch for MOA extraction...")
                    xml_content = client.fetch_spl_xml(spl.set_id)
                    
                    if xml_content:
                        print(f"    ✓ XML fetched ({len(xml_content)} bytes)")
                        
                        moa_text = client.parse_moa_from_xml(xml_content)
                        if moa_text:
                            print(f"    ✓ MOA extracted: {moa_text[:200]}...")
                        else:
                            print(f"    ⚠️  No MOA section found in XML")
                    else:
                        print(f"    ⚠️  XML fetch failed")
        else:
            print(f"⚠️  WARNING: No SPLs found for RxCUI {test_rxcui}")
        
        return len(spls) > 0
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False


def test_pubmed_client():
    """Test PubMed client with real API."""
    print_header("TEST 3: PubMed Client")
    
    # Note: PubMed requires email per NCBI terms of service
    client = get_pubmed_client(email="test@example.com")
    
    test_drug = "metoprolol"
    
    print(f"Searching PubMed for {test_drug} MOA literature...")
    print(f"(Limited to 5 results for testing)")
    
    try:
        abstracts = client.search_moa(test_drug, max_results=5)
        
        if abstracts:
            print(f"✅ SUCCESS: Found {len(abstracts)} abstract(s)")
            
            for i, abstract in enumerate(abstracts[:3], 1):  # Show first 3
                print(f"\n  Abstract {i}:")
                print(f"    PMID: {abstract.pmid}")
                print(f"    Title: {abstract.title}")
                print(f"    Year: {abstract.pub_year}")
                print(f"    Is Review: {abstract.is_review()}")
                
                if abstract.has_abstract():
                    preview = abstract.abstract[:150]
                    print(f"    Preview: {preview}...")
        else:
            print(f"⚠️  WARNING: No abstracts found for '{test_drug}'")
        
        return len(abstracts) > 0
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_ingestion_service():
    """Test complete ingestion pipeline."""
    print_header("TEST 4: Complete Ingestion Pipeline")
    
    # Initialize service
    service = get_ingestion_service(pubmed_email="test@example.com")
    
    # Create test drug
    drug = DrugMolecule(
        rxcui="6918",
        inn_name="metoprolol"
    )
    
    print(f"Running complete MOA ingestion for {drug.inn_name}...")
    print(f"This will try: openFDA → DailyMed → PubMed (with fallback logic)")
    
    try:
        result = service.ingest_moa(drug)
        
        print(f"\n📊 INGESTION RESULTS:")
        print(f"  Drug: {result.drug_inn} (RxCUI: {result.drug_rxcui})")
        print(f"  MOA Facts Created: {len(result.moa_facts)}")
        print(f"  Highest Confidence: {result.get_highest_confidence():.2f}")
        print(f"  Source Summary: {result.get_source_summary()}")
        
        print(f"\n📍 SOURCE ATTEMPTS:")
        print(f"  openFDA: {'✓ Success' if result.openfda_success else ('✗ Failed' if result.openfda_attempted else '- Not attempted')}")
        print(f"  DailyMed: {'✓ Success' if result.dailymed_success else ('✗ Failed' if result.dailymed_attempted else '- Not attempted')}")
        print(f"  PubMed:   {'✓ Success' if result.pubmed_success else ('✗ Failed' if result.pubmed_attempted else '- Not attempted')}")
        
        if result.warnings:
            print(f"\n⚠️  WARNINGS:")
            for warning in result.warnings:
                print(f"    - {warning}")
        
        if result.errors:
            print(f"\n❌ ERRORS:")
            for error in result.errors:
                print(f"    - {error}")
        
        if result.has_moa():
            print(f"\n📝 MOA FACTS:")
            for i, fact in enumerate(result.moa_facts[:3], 1):  # Show first 3
                print(f"\n  Fact {i}:")
                print(f"    Source: {fact.source} (ID: {fact.source_id})")
                print(f"    Confidence: {fact.confidence:.2f}")
                print(f"    Extraction Method: {fact.extraction_method}")
                print(f"    Has Raw Text: {'✓' if fact.raw_moa_text else '✗'}")
                
                if fact.raw_moa_text:
                    preview = fact.raw_moa_text[:150].replace('\n', ' ')
                    print(f"    Preview: {preview}...")
            
            print(f"\n✅ PHASE 2 INGESTION SUCCESSFUL!")
            return True
        else:
            print(f"\n❌ NO MOA FACTS CREATED")
            return False
        
    except Exception as e:
        print(f"\n❌ INGESTION ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_alternative_drug():
    """Test with aspirin as alternative."""
    print_header("TEST 5: Alternative Drug - Aspirin")
    
    service = get_ingestion_service(pubmed_email="test@example.com")
    
    drug = DrugMolecule(
        rxcui="1191",
        inn_name="aspirin"
    )
    
    print(f"Testing with {drug.inn_name} (RxCUI: {drug.rxcui})...")
    
    try:
        result = service.ingest_moa(drug)
        
        print(f"\n📊 RESULTS:")
        print(f"  MOA Facts: {len(result.moa_facts)}")
        print(f"  Confidence: {result.get_highest_confidence():.2f}")
        print(f"  Sources: {result.get_source_summary()}")
        
        return result.has_moa()
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False


def main():
    """Run all tests."""
    print("\n" + "═" * 80)
    print("  PHASE 2 — MOA INGESTION CLIENT TESTS")
    print("═" * 80)
    print("\n⚠️  Note: These tests make real API calls to:")
    print("  - openFDA (public, rate limited)")
    print("  - DailyMed (public)")
    print("  - PubMed (public, requires email)")
    print("\n⏱  This may take 30-60 seconds...")
    
    results = {
        "OpenFDA Client": False,
        "DailyMed Client": False,
        "PubMed Client": False,
        "Ingestion Service": False,
        "Alternative Drug": False
    }
    
    # Run tests
    results["OpenFDA Client"] = test_openfda_client()
    results["DailyMed Client"] = test_dailymed_client()
    results["PubMed Client"] = test_pubmed_client()
    results["Ingestion Service"] = test_ingestion_service()
    results["Alternative Drug"] = test_alternative_drug()
    
    # Summary
    print_header("TEST SUMMARY")
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for test_name, passed_status in results.items():
        status = "✅ PASS" if passed_status else "❌ FAIL"
        print(f"  {status}  {test_name}")
    
    print(f"\n📊 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Phase 2 ingestion is fully operational.")
    elif passed > 0:
        print(f"\n⚠️  PARTIAL SUCCESS: {passed} out of {total} tests passed.")
        print("   Check warnings/errors above for details.")
    else:
        print("\n❌ ALL TESTS FAILED. Check API connectivity and credentials.")
    
    print("\n" + "═" * 80)


if __name__ == "__main__":
    main()
