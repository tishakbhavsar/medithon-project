"""
Test target extraction from MOA text.

Verifies regex-based extraction of biological targets and interaction types.
"""

from ontology import DrugMolecule
from phase2_ingestion import (
    PharmacologyIngestionService,
    RegexTargetExtractor,
    MIN_EXTRACTION_CONFIDENCE
)


def test_regex_extractor():
    """Test RegexTargetExtractor with real MOA text examples."""
    
    print("=" * 80)
    print("  TESTING REGEX TARGET EXTRACTOR")
    print("=" * 80)
    print()
    
    extractor = RegexTargetExtractor()
    
    test_cases = [
        {
            "drug": "Metoprolol",
            "text": "Metoprolol is a beta-1-selective (cardioselective) adrenergic receptor blocking agent.",
            "expected_target": "beta-1 adrenergic receptor",
            "expected_interaction": "antagonist"
        },
        {
            "drug": "Lisinopril",
            "text": "Lisinopril inhibits angiotensin-converting enzyme (ACE) which is responsible for the conversion of angiotensin I to angiotensin II.",
            "expected_target": "angiotensin-converting enzyme",
            "expected_interaction": "inhibitor"
        },
        {
            "drug": "Losartan",
            "text": "Losartan is an angiotensin II receptor blocker (ARB) that blocks the vasoconstrictor and aldosterone-secreting effects of angiotensin II.",
            "expected_target": "angiotensin II type 1 receptor",
            "expected_interaction": "antagonist"
        },
        {
            "drug": "Ibuprofen",
            "text": "Ibuprofen inhibits cyclooxygenase-1 and cyclooxygenase-2 (COX-1 and COX-2), blocking prostaglandin synthesis.",
            "expected_target": "cyclooxygenase",
            "expected_interaction": "inhibitor"
        },
        {
            "drug": "Sertraline",
            "text": "Sertraline is a selective serotonin reuptake inhibitor (SSRI) that blocks the reuptake of serotonin.",
            "expected_target": "serotonin transporter",
            "expected_interaction": "inhibitor"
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
            print(f"     Expected: {case['expected_target']} ({case['expected_interaction']})")
            failed += 1
        else:
            best = extractions[0]
            print(f"  ✅ Target: {best.target_name}")
            print(f"  ✅ Interaction: {best.interaction_type}")
            print(f"  ✅ Confidence: {best.confidence:.2f}")
            print(f"  ✅ Meets Threshold: {best.confidence >= MIN_EXTRACTION_CONFIDENCE}")
            
            # Verify expected values
            if case['expected_target'] in best.target_name and case['expected_interaction'] in best.interaction_type:
                print(f"  ✅ PASS: Correct extraction")
                passed += 1
            else:
                print(f"  ❌ FAIL: Incorrect extraction")
                print(f"     Expected: {case['expected_target']} ({case['expected_interaction']})")
                failed += 1
        
        print()
        print("-" * 80)
        print()
    
    print("=" * 80)
    print(f"  RESULTS: {passed}/{len(test_cases)} tests passed")
    print("=" * 80)
    print()


def test_end_to_end_extraction():
    """Test end-to-end target extraction via ingestion service."""
    
    print("=" * 80)
    print("  END-TO-END EXTRACTION TEST")
    print("=" * 80)
    print()
    
    # Create drug molecule
    metoprolol = DrugMolecule(
        rxcui="6918",
        inn_name="metoprolol",
        molecule_class="beta blocker"
    )
    
    print(f"Testing with: {metoprolol.inn_name} (RxCUI: {metoprolol.rxcui})")
    print()
    
    # Run ingestion
    service = PharmacologyIngestionService()
    result = service.ingest_moa(metoprolol)
    
    print(f"MOA Facts Created: {len(result.moa_facts)}")
    print()
    
    if not result.moa_facts:
        print("❌ No MOA facts created")
        return
    
    # Check for target extraction
    facts_with_targets = [f for f in result.moa_facts if f.target_id is not None]
    
    print(f"Facts with Targets: {len(facts_with_targets)}/{len(result.moa_facts)}")
    print()
    
    if facts_with_targets:
        print("✅ TARGET EXTRACTION SUCCESSFUL!")
        print()
        
        for i, fact in enumerate(facts_with_targets[:3], 1):  # Show first 3
            print(f"Fact {i}:")
            print(f"  Source: {fact.source}")
            print(f"  Target: {fact.target_id}")
            print(f"  Interaction: {fact.interaction_type}")
            print(f"  Confidence: {fact.confidence:.2f}")
            print(f"  MOA Preview: {fact.raw_moa_text[:150]}...")
            print()
    else:
        print("⚠️  NO TARGETS EXTRACTED")
        print("   This could mean:")
        print("   - MOA text doesn't match regex patterns")
        print("   - Extraction confidence below threshold")
        print()


if __name__ == "__main__":
    test_regex_extractor()
    print()
    test_end_to_end_extraction()
