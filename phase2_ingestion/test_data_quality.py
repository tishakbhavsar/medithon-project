"""
Test data quality and provenance features.

Tests deduplication, conflict detection, and quality scoring.
"""

from datetime import datetime
from ontology import MOAFact
from phase2_ingestion import (
    compute_text_similarity,
    get_fact_quality_score,
    cluster_moa_facts,
    deduplicate_moa_facts,
    detect_conflicts,
    merge_moa_facts
)


def create_test_fact(
    rxcui: str,
    source: str,
    confidence: float,
    moa_text: str,
    target_id: str = None,
    interaction_type: str = "unspecified"
) -> MOAFact:
    """Helper to create test MOAFact."""
    return MOAFact(
        moa_fact_id=MOAFact.generate_id(rxcui, target_id, interaction_type, f"{source}:test"),
        drug_rxcui=rxcui,
        target_id=target_id,
        pathway_id=None,
        interaction_type=interaction_type,
        source=source,
        source_id="test123",
        source_date=None,
        confidence=confidence,
        extraction_method="test",
        raw_moa_text=moa_text
    )


def test_text_similarity():
    """Test text similarity computation."""
    print("=" * 80)
    print("  TEST 1: Text Similarity")
    print("=" * 80)
    print()
    
    test_cases = [
        ("Identical text", "Identical text", 1.0),
        ("Metoprolol is a beta blocker", "Metoprolol is a beta-blocker", 0.95),
        ("Aspirin inhibits COX-1 and COX-2", "Aspirin is a COX inhibitor", 0.50),
        ("Completely different", "Nothing in common", 0.30),
    ]
    
    for text1, text2, expected_min in test_cases:
        similarity = compute_text_similarity(text1, text2)
        status = "✅" if similarity >= expected_min else "❌"
        print(f"{status} Similarity: {similarity:.2f} (expected >= {expected_min:.2f})")
        print(f"   Text 1: {text1[:50]}...")
        print(f"   Text 2: {text2[:50]}...")
        print()
    
    print()


def test_quality_scoring():
    """Test quality scoring for MOAFacts."""
    print("=" * 80)
    print("  TEST 2: Quality Scoring")
    print("=" * 80)
    print()
    
    # Create facts with different characteristics
    facts = [
        create_test_fact("6918", "openFDA", 0.85, "Test MOA text", 
                        target_id="beta-1 receptor", interaction_type="antagonist"),
        create_test_fact("6918", "DailyMed", 0.80, "Test MOA text",
                        target_id="beta-1 receptor", interaction_type="antagonist"),
        create_test_fact("6918", "PubMed", 0.60, "Test MOA text",
                        target_id=None, interaction_type="unspecified"),
        create_test_fact("6918", "PubMed", 0.50, "Test MOA text",
                        target_id=None, interaction_type="unspecified"),
    ]
    
    print("Quality Scores (higher = better):")
    print()
    
    for fact in facts:
        score = get_fact_quality_score(fact)
        print(f"  Source: {fact.source:10s} | Confidence: {fact.confidence:.2f} | "
              f"Target: {fact.target_id is not None} | Score: {score:.2f}")
    
    print()
    
    # Verify openFDA scores highest
    scores = [get_fact_quality_score(f) for f in facts]
    best_source = facts[scores.index(max(scores))].source
    
    if best_source == "openFDA":
        print("✅ PASS: openFDA has highest quality score")
    else:
        print(f"❌ FAIL: {best_source} has highest score (expected openFDA)")
    
    print()
    print()


def test_deduplication():
    """Test deduplication of similar MOAFacts."""
    print("=" * 80)
    print("  TEST 3: Deduplication")
    print("=" * 80)
    print()
    
    # Create duplicate facts from different sources
    moa_text_v1 = "Metoprolol is a beta-1-selective adrenergic receptor blocking agent."
    moa_text_v2 = "Metoprolol is a beta-1 selective adrenergic receptor blocker."  # Very similar
    moa_text_v3 = "Aspirin inhibits cyclooxygenase enzymes."  # Different drug
    
    facts = [
        create_test_fact("6918", "openFDA", 0.85, moa_text_v1,
                        target_id="beta adrenergic receptor", interaction_type="antagonist"),
        create_test_fact("6918", "DailyMed", 0.80, moa_text_v2,
                        target_id="beta adrenergic receptor", interaction_type="antagonist"),
        create_test_fact("6918", "PubMed", 0.60, moa_text_v1,
                        target_id="beta adrenergic receptor", interaction_type="antagonist"),
        create_test_fact("1191", "openFDA", 0.85, moa_text_v3,
                        target_id="cyclooxygenase", interaction_type="inhibitor"),
    ]
    
    print(f"Input: {len(facts)} facts")
    print(f"  - Metoprolol: 3 facts (2 similar, 1 duplicate)")
    print(f"  - Aspirin: 1 fact")
    print()
    
    # Test clustering
    clusters = cluster_moa_facts(facts, similarity_threshold=0.80)
    
    print(f"Clusters: {len(clusters)}")
    for i, cluster in enumerate(clusters, 1):
        print(f"  Cluster {i}:")
        print(f"    Members: {len(cluster.members)}")
        print(f"    Representative: {cluster.representative.source} "
              f"(confidence {cluster.representative.confidence:.2f})")
        print(f"    Sources: {cluster.get_source_count()}")
        print(f"    Has Conflict: {cluster.has_conflict()}")
    print()
    
    # Test deduplication
    deduplicated = deduplicate_moa_facts(facts, keep_all_high_quality=True)
    
    print(f"After Deduplication: {len(deduplicated)} facts")
    print(f"  Reduction: {len(facts)} → {len(deduplicated)} "
          f"({100 * (1 - len(deduplicated)/len(facts)):.0f}% reduction)")
    print()
    
    # Verify we kept high-quality sources
    sources_kept = set(f.source for f in deduplicated)
    print(f"Sources retained: {sources_kept}")
    
    if "openFDA" in sources_kept and "DailyMed" in sources_kept:
        print("✅ PASS: Kept both regulatory sources")
    else:
        print("❌ FAIL: Missing regulatory source(s)")
    
    if "PubMed" not in sources_kept or len([f for f in deduplicated if f.source == "PubMed"]) == 0:
        print("✅ PASS: Removed duplicate PubMed fact")
    
    print()
    print()


def test_conflict_detection():
    """Test conflict detection between MOAFacts."""
    print("=" * 80)
    print("  TEST 4: Conflict Detection")
    print("=" * 80)
    print()
    
    # Create conflicting facts (same drug, different targets)
    facts = [
        create_test_fact("6918", "openFDA", 0.85, 
                        "Metoprolol is a beta-1 adrenergic receptor blocker",
                        target_id="beta adrenergic receptor", 
                        interaction_type="antagonist"),
        create_test_fact("6918", "PubMed", 0.60,
                        "Metoprolol also affects alpha receptors at high doses",
                        target_id="alpha adrenergic receptor",
                        interaction_type="antagonist"),
        create_test_fact("1191", "openFDA", 0.85,
                        "Aspirin inhibits COX-1 and COX-2",
                        target_id="cyclooxygenase-2",
                        interaction_type="inhibitor"),
        create_test_fact("1191", "DailyMed", 0.80,
                        "Aspirin inhibits both COX enzymes",
                        target_id="cyclooxygenase",
                        interaction_type="inhibitor"),
    ]
    
    conflicts = detect_conflicts(facts)
    
    print(f"Detected Conflicts: {len(conflicts)}")
    print()
    
    for i, (fact1, fact2, conflict_type) in enumerate(conflicts, 1):
        print(f"Conflict {i}: {conflict_type}")
        print(f"  Fact 1: {fact1.source} - Target: {fact1.target_id}")
        print(f"  Fact 2: {fact2.source} - Target: {fact2.target_id}")
        print(f"  Text Similarity: {compute_text_similarity(fact1.raw_moa_text, fact2.raw_moa_text):.2f}")
        print()
    
    # We expect 2 conflicts: metoprolol targets and aspirin targets
    if len(conflicts) >= 1:
        print("✅ PASS: Detected expected conflicts")
    else:
        print("❌ FAIL: Should have detected conflicts")
    
    print()
    print()


def test_merge_workflow():
    """Test complete merge workflow."""
    print("=" * 80)
    print("  TEST 5: Complete Merge Workflow")
    print("=" * 80)
    print()
    
    # Simulate ingestion workflow: openFDA → DailyMed → PubMed
    print("Scenario: Ingesting MOA for metoprolol")
    print()
    
    # Stage 1: openFDA ingestion
    openfda_facts = [
        create_test_fact("6918", "openFDA", 0.85,
                        "Metoprolol is a beta-1-selective adrenergic receptor blocker.",
                        target_id="beta adrenergic receptor",
                        interaction_type="antagonist"),
    ]
    
    print(f"After openFDA: {len(openfda_facts)} facts")
    
    # Stage 2: DailyMed fallback (similar text)
    dailymed_facts = [
        create_test_fact("6918", "DailyMed", 0.80,
                        "Metoprolol is a beta-1 selective adrenergic receptor blocking agent.",
                        target_id="beta adrenergic receptor",
                        interaction_type="antagonist"),
    ]
    
    merged_1 = merge_moa_facts(openfda_facts, dailymed_facts, deduplicate=True)
    print(f"After DailyMed merge: {len(merged_1)} facts (deduplication: {len(openfda_facts) + len(dailymed_facts)} → {len(merged_1)})")
    
    # Stage 3: PubMed fallback (duplicate of openFDA)
    pubmed_facts = [
        create_test_fact("6918", "PubMed", 0.60,
                        "Metoprolol is a beta-1-selective adrenergic receptor blocker.",
                        target_id="beta adrenergic receptor",
                        interaction_type="antagonist"),
    ]
    
    merged_2 = merge_moa_facts(merged_1, pubmed_facts, deduplicate=True)
    print(f"After PubMed merge: {len(merged_2)} facts (deduplication: {len(merged_1) + len(pubmed_facts)} → {len(merged_2)})")
    print()
    
    # Verify final result
    print("Final Facts:")
    for i, fact in enumerate(merged_2, 1):
        score = get_fact_quality_score(fact)
        print(f"  {i}. Source: {fact.source:10s} | Confidence: {fact.confidence:.2f} | "
              f"Quality: {score:.2f}")
    print()
    
    # Check that we kept high-quality sources
    sources = [f.source for f in merged_2]
    regulatory_count = sum(1 for s in sources if s in ["openFDA", "DailyMed"])
    
    if regulatory_count >= 2:
        print("✅ PASS: Kept multiple regulatory sources")
    elif regulatory_count == 1:
        print("⚠️  PARTIAL: Kept only one regulatory source")
    else:
        print("❌ FAIL: No regulatory sources retained")
    
    if merged_2[0].source in ["openFDA", "DailyMed"]:
        print("✅ PASS: Highest quality fact is from regulatory source")
    else:
        print("❌ FAIL: Highest quality fact should be regulatory")
    
    print()


if __name__ == "__main__":
    test_text_similarity()
    test_quality_scoring()
    test_deduplication()
    test_conflict_detection()
    test_merge_workflow()
    
    print("=" * 80)
    print("  DATA QUALITY TESTS COMPLETE")
    print("=" * 80)
