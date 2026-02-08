"""
Phase 2 Part 4: Data Quality & Provenance

Handles deduplication, conflict resolution, and quality scoring for MOAFacts.

Strategy:
- Deduplicate similar MOA text from multiple sources
- Resolve conflicts (contradictory targets/interactions)
- Prefer regulatory sources (openFDA, DailyMed) over literature (PubMed)
"""

from typing import List, Set, Tuple, Dict
from dataclasses import dataclass
from difflib import SequenceMatcher

from ontology import MOAFact


# Source authority ranking (higher = more authoritative)
SOURCE_AUTHORITY = {
    "openFDA": 100,     # FDA-approved labels (gold standard)
    "DailyMed": 90,     # NLM regulatory database
    "PubMed": 50,       # Literature (variable quality)
}


@dataclass
class MOAFactCluster:
    """
    A cluster of similar MOAFacts from different sources.
    
    Represents the same pharmacological information discovered
    via multiple sources with varying confidence/quality.
    """
    representative: MOAFact  # Highest quality fact in cluster
    members: List[MOAFact]   # All facts in cluster
    similarity_scores: Dict[str, float]  # fact.moa_fact_id -> similarity to representative
    
    def get_source_count(self) -> Dict[str, int]:
        """Count facts by source."""
        counts = {}
        for fact in self.members:
            counts[fact.source] = counts.get(fact.source, 0) + 1
        return counts
    
    def has_conflict(self) -> bool:
        """Check if cluster has conflicting target/interaction information."""
        if len(self.members) <= 1:
            return False
        
        # Get unique targets and interactions
        targets = set(f.target_id for f in self.members if f.target_id)
        interactions = set(f.interaction_type for f in self.members if f.interaction_type != "unspecified")
        
        # Conflict if multiple different targets or interactions
        return len(targets) > 1 or len(interactions) > 1


def compute_text_similarity(text1: str, text2: str) -> float:
    """
    Compute similarity between two MOA texts.
    
    Uses SequenceMatcher for quick text similarity.
    Returns score 0.0-1.0 (1.0 = identical).
    
    Args:
        text1: First MOA text
        text2: Second MOA text
        
    Returns:
        Similarity score 0.0-1.0
    """
    if not text1 or not text2:
        return 0.0
    
    # Normalize: lowercase, strip whitespace
    t1 = text1.lower().strip()
    t2 = text2.lower().strip()
    
    if t1 == t2:
        return 1.0
    
    # Use SequenceMatcher for fuzzy comparison
    return SequenceMatcher(None, t1, t2).ratio()


def is_duplicate(fact1: MOAFact, fact2: MOAFact, similarity_threshold: float = 0.80) -> bool:
    """
    Determine if two MOAFacts are duplicates.
    
    Criteria:
    - Same drug (rxcui)
    - Similar MOA text (>= threshold)
    - Same target/interaction (if both extracted)
    
    Args:
        fact1: First MOAFact
        fact2: Second MOAFact
        similarity_threshold: Minimum text similarity to consider duplicate
        
    Returns:
        True if facts are duplicates
    """
    # Must be for same drug
    if fact1.drug_rxcui != fact2.drug_rxcui:
        return False
    
    # Check text similarity
    text_similarity = compute_text_similarity(fact1.raw_moa_text, fact2.raw_moa_text)
    
    if text_similarity < similarity_threshold:
        return False
    
    # If both have targets, they should match
    if fact1.target_id and fact2.target_id:
        if fact1.target_id != fact2.target_id:
            return False
    
    # If both have interactions, they should match
    if (fact1.interaction_type != "unspecified" and 
        fact2.interaction_type != "unspecified"):
        if fact1.interaction_type != fact2.interaction_type:
            return False
    
    return True


def get_fact_quality_score(fact: MOAFact) -> float:
    """
    Calculate quality score for a MOAFact.
    
    Factors:
    - Source authority (openFDA > DailyMed > PubMed)
    - Confidence score
    - Target extraction (bonus if target identified)
    
    Returns:
        Quality score (higher = better)
    """
    # Base score from source authority
    authority = SOURCE_AUTHORITY.get(fact.source, 0)
    
    # Weight by confidence
    weighted_score = authority * fact.confidence
    
    # Bonus for target extraction
    if fact.target_id is not None and fact.target_id != "":
        weighted_score *= 1.2  # 20% bonus
    
    # Bonus for interaction type
    if fact.interaction_type != "unspecified":
        weighted_score *= 1.1  # 10% bonus
    
    return weighted_score


def cluster_moa_facts(facts: List[MOAFact], similarity_threshold: float = 0.80) -> List[MOAFactCluster]:
    """
    Cluster similar MOAFacts together.
    
    Groups facts that represent the same pharmacological information
    from different sources. Within each cluster, selects the highest
    quality fact as representative.
    
    Args:
        facts: List of MOAFacts to cluster
        similarity_threshold: Minimum similarity for clustering
        
    Returns:
        List of MOAFactCluster objects
    """
    if not facts:
        return []
    
    clusters: List[MOAFactCluster] = []
    unclustered = facts.copy()
    
    while unclustered:
        # Start new cluster with first unclustered fact
        seed = unclustered.pop(0)
        cluster_members = [seed]
        
        # Find all facts similar to seed
        remaining = []
        for fact in unclustered:
            if is_duplicate(seed, fact, similarity_threshold):
                cluster_members.append(fact)
            else:
                remaining.append(fact)
        
        unclustered = remaining
        
        # Select representative (highest quality)
        cluster_members.sort(key=get_fact_quality_score, reverse=True)
        representative = cluster_members[0]
        
        # Compute similarity scores
        similarity_scores = {}
        for member in cluster_members:
            similarity_scores[member.moa_fact_id] = compute_text_similarity(
                representative.raw_moa_text,
                member.raw_moa_text
            )
        
        cluster = MOAFactCluster(
            representative=representative,
            members=cluster_members,
            similarity_scores=similarity_scores
        )
        
        clusters.append(cluster)
    
    return clusters


def deduplicate_moa_facts(
    facts: List[MOAFact],
    similarity_threshold: float = 0.80,
    keep_all_high_quality: bool = False
) -> List[MOAFact]:
    """
    Deduplicate MOAFacts using clustering.
    
    Strategy:
    - Cluster similar facts
    - Keep representative from each cluster
    - Optionally keep all high-quality regulatory sources
    
    Args:
        facts: List of MOAFacts to deduplicate
        similarity_threshold: Minimum similarity for clustering
        keep_all_high_quality: If True, keep all regulatory sources even if similar
        
    Returns:
        Deduplicated list of MOAFacts
    """
    if not facts:
        return []
    
    # Cluster facts
    clusters = cluster_moa_facts(facts, similarity_threshold)
    
    deduplicated = []
    
    for cluster in clusters:
        # Always include representative
        deduplicated.append(cluster.representative)
        
        # If keep_all_high_quality, also include other regulatory sources
        if keep_all_high_quality:
            for member in cluster.members:
                if member.moa_fact_id == cluster.representative.moa_fact_id:
                    continue
                
                # Keep if from different regulatory source
                if (member.source in ["openFDA", "DailyMed"] and 
                    member.source != cluster.representative.source):
                    deduplicated.append(member)
    
    # Sort by quality score
    deduplicated.sort(key=get_fact_quality_score, reverse=True)
    
    return deduplicated


def detect_conflicts(facts: List[MOAFact]) -> List[Tuple[MOAFact, MOAFact, str]]:
    """
    Detect conflicting MOAFacts.
    
    Returns pairs of facts that contradict each other:
    - Same drug, different targets
    - Same drug, different interaction types
    
    Args:
        facts: List of MOAFacts to check
        
    Returns:
        List of (fact1, fact2, conflict_type) tuples
    """
    conflicts = []
    
    # Group by drug
    by_drug: Dict[str, List[MOAFact]] = {}
    for fact in facts:
        if fact.drug_rxcui not in by_drug:
            by_drug[fact.drug_rxcui] = []
        by_drug[fact.drug_rxcui].append(fact)
    
    # Check for conflicts within each drug
    for drug_rxcui, drug_facts in by_drug.items():
        # Only check if we have extracted targets/interactions
        facts_with_targets = [f for f in drug_facts if f.target_id]
        
        if len(facts_with_targets) < 2:
            continue
        
        # Compare all pairs
        for i in range(len(facts_with_targets)):
            for j in range(i + 1, len(facts_with_targets)):
                fact1 = facts_with_targets[i]
                fact2 = facts_with_targets[j]
                
                # Check if similar text (not duplicates)
                similarity = compute_text_similarity(fact1.raw_moa_text, fact2.raw_moa_text)
                
                # Different targets
                if fact1.target_id != fact2.target_id and similarity < 0.80:
                    conflicts.append((fact1, fact2, "different_target"))
                
                # Different interaction types
                elif (fact1.interaction_type != "unspecified" and 
                      fact2.interaction_type != "unspecified" and
                      fact1.interaction_type != fact2.interaction_type and
                      similarity < 0.80):
                    conflicts.append((fact1, fact2, "different_interaction"))
    
    return conflicts


def merge_moa_facts(
    existing_facts: List[MOAFact],
    new_facts: List[MOAFact],
    deduplicate: bool = True
) -> List[MOAFact]:
    """
    Merge new MOAFacts with existing ones.
    
    High-level merge strategy:
    1. Combine all facts
    2. Deduplicate if requested
    3. Sort by quality score
    
    Args:
        existing_facts: Previously ingested facts
        new_facts: Newly ingested facts
        deduplicate: Whether to deduplicate similar facts
        
    Returns:
        Merged and optionally deduplicated list
    """
    all_facts = existing_facts + new_facts
    
    if deduplicate:
        all_facts = deduplicate_moa_facts(all_facts, keep_all_high_quality=True)
    else:
        # Just sort by quality
        all_facts.sort(key=get_fact_quality_score, reverse=True)
    
    return all_facts
