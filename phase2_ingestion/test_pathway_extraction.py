"""
Test pathway extraction from MOA text.

Verifies regex-based extraction of biological pathways.
"""

from ontology import DrugMolecule
from phase2_ingestion import (
    PharmacologyIngestionService,
    PathwayExtractor,
    MIN_PATHWAY_CONFIDENCE
)


def test_pathway_extractor():
    """Test PathwayExtractor with real MOA text examples."""
    
    print("=" * 80)
    print("  TESTING PATHWAY EXTRACTOR")
    print("=" * 80)
    print()
    
    extractor = PathwayExtractor()
    
    test_cases = [
        {
            "drug": "Lisinopril",
            "text": "Lisinopril inhibits angiotensin-converting enzyme (ACE) in the renin-angiotensin-aldosterone system (RAAS), preventing the conversion of angiotensin I to angiotensin II.",
            "expected_pathway": "renin-angiotensin-aldosterone system"
        },
        {
            "drug": "Metoprolol",
            "text": "Metoprolol blocks beta-1 adrenergic receptors, reducing sympathetic nervous system activity and cardiac output.",
            "expected_pathway": "sympathetic nervous system"
        },
        {
            "drug": "Ibuprofen",
            "text": "Ibuprofen inhibits cyclooxygenase enzymes in the prostaglandin synthesis pathway, reducing inflammation and pain.",
            "expected_pathway": "prostaglandin synthesis pathway"
        },
        {
            "drug": "Atorvastatin",
            "text": "Atorvastatin inhibits HMG-CoA reductase in the cholesterol biosynthesis pathway, lowering LDL cholesterol levels.",
            "expected_pathway": "cholesterol biosynthesis"
        },
        {
            "drug": "Fluoxetine",
            "text": "Fluoxetine selectively inhibits serotonin reuptake, increasing serotonin signaling in the CNS.",
            "expected_pathway": "serotonin signaling pathway"
        },
    ]
    
    passed = 0
    failed = 0
    
    for i, case in enumerate(test_cases, 1):
        print(f"Test Case {i}: {case['drug']}")
        print(f"  Text: {case['text'][:100]}...")
        print()
        
        extractions = extractor.extract(case['text'])
        
        if not extractions:
            print(f"  ❌ FAIL: No extractions found")
            print(f"     Expected: {case['expected_pathway']}")
            failed += 1
        else:
            best = extractions[0]
            print(f"  ✅ Pathway: {best.pathway_name}")
            print(f"  ✅ Confidence: {best.confidence:.2f}")
            print(f"  ✅ Meets Threshold: {best.confidence >= MIN_PATHWAY_CONFIDENCE}")
            
            # Verify expected values
            if case['expected_pathway'] in best.pathway_name:
                print(f"  ✅ PASS: Correct extraction")
                passed += 1
            else:
                print(f"  ❌ FAIL: Incorrect extraction")
                print(f"     Expected: {case['expected_pathway']}")
                failed += 1
        
        print()
        print("-" * 80)
        print()
    
    print("=" * 80)
    print(f"  RESULTS: {passed}/{len(test_cases)} tests passed")
    print("=" * 80)
    print()


def test_end_to_end_pathway_extraction():
    """Test end-to-end pathway extraction via ingestion service."""
    
    print("=" * 80)
    print("  END-TO-END PATHWAY EXTRACTION TEST")
    print("=" * 80)
    print()
    
    # Create drug molecule
    lisinopril = DrugMolecule(
        rxcui="29046",
        inn_name="lisinopril",
        molecule_class="ACE inhibitor"
    )
    
    print(f"Testing with: {lisinopril.inn_name} (RxCUI: {lisinopril.rxcui})")
    print()
    
    # Run ingestion
    service = PharmacologyIngestionService()
    result = service.ingest_moa(lisinopril)
    
    print(f"MOA Facts Created: {len(result.moa_facts)}")
    print()
    
    if not result.moa_facts:
        print("❌ No MOA facts created")
        return
    
    # Check for pathway extraction
    facts_with_pathways = [f for f in result.moa_facts if f.pathway_id is not None]
    
    print(f"Facts with Pathways: {len(facts_with_pathways)}/{len(result.moa_facts)}")
    print()
    
    if facts_with_pathways:
        print("✅ PATHWAY EXTRACTION SUCCESSFUL!")
        print()
        
        # Show unique pathways
        unique_pathways = set(f.pathway_id for f in facts_with_pathways)
        
        print("Identified Pathways:")
        for pathway in unique_pathways:
            print(f"  • {pathway}")
        print()
        
        # Show example
        for i, fact in enumerate(facts_with_pathways[:2], 1):  # Show first 2
            print(f"Example {i}:")
            print(f"  Source: {fact.source}")
            print(f"  Target: {fact.target_id}")
            print(f"  Pathway: {fact.pathway_id}")
            print(f"  Interaction: {fact.interaction_type}")
            print(f"  Confidence: {fact.confidence:.2f}")
            print(f"  MOA Preview: {fact.raw_moa_text[:150]}...")
            print()
    else:
        print("⚠️  NO PATHWAYS EXTRACTED")
        print("   This could mean:")
        print("   - MOA text doesn't mention pathways")
        print("   - Pathway names don't match regex patterns")
        print("   - Extraction confidence below threshold")
        print()


if __name__ == "__main__":
    test_pathway_extractor()
    print()
    test_end_to_end_pathway_extraction()
