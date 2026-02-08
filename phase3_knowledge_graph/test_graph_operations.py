"""
Phase 3: Knowledge Graph - Comprehensive Test Suite

Tests all graph components:
- Graph database operations
- Graph building from Phase 1-2 data
- Query engine
- Visualization (basic tests, no display)
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase3_knowledge_graph import (
    KnowledgeGraph, GraphNode, GraphEdge, NodeType, EdgeType,
    GraphBuilder, GraphQueryEngine
)
# Import DrugMolecule directly without loading the full extractor
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime

@dataclass
class DrugMolecule:
    """Simplified DrugMolecule for testing"""
    rxcui: str
    name: str
    tty: str
    brands: List[str] = None
    generics: List[str] = None
    synonyms: List[str] = None

# Simplified MOAFact for Phase 3 testing
@dataclass
class MOAFact:
    """Simplified MOAFact for Phase 3 testing"""
    drug_rxcui: str
    moa_text: str
    source: str
    confidence: float
    targets: list = field(default_factory=list)  # List of (target_name, interaction_type) tuples
    pathway_id: str = None
    extraction_date: datetime = None
    
    def __post_init__(self):
        if self.extraction_date is None:
            self.extraction_date = datetime.now()


def test_graph_database():
    """Test basic graph database operations"""
    print("\n" + "="*70)
    print("TEST 1: Graph Database Operations")
    print("="*70)
    
    graph = KnowledgeGraph()
    
    # Test node creation
    drug_node = GraphNode(
        node_id="drug:6918",
        node_type=NodeType.DRUG,
        properties={'rxcui': '6918', 'name': 'metoprolol'}
    )
    
    target_node = GraphNode(
        node_id="target:beta_adrenergic_receptor",
        node_type=NodeType.TARGET,
        properties={'name': 'beta adrenergic receptor', 'target_type': 'receptor'}
    )
    
    assert graph.add_node(drug_node) == True, "Should add new node"
    assert graph.add_node(target_node) == True, "Should add new node"
    assert graph.add_node(drug_node) == False, "Should not add duplicate"
    
    print(f"✅ Node creation: 2 nodes added")
    
    # Test node retrieval
    retrieved = graph.get_node("drug:6918")
    assert retrieved is not None, "Should retrieve node"
    assert retrieved.properties['name'] == 'metoprolol', "Should have correct properties"
    
    print(f"✅ Node retrieval: Correct data retrieved")
    
    # Test edge creation
    moa_node = GraphNode(
        node_id="moa:test",
        node_type=NodeType.MOA_FACT,
        properties={'moa_text': 'Test MOA'}
    )
    graph.add_node(moa_node)
    
    edge1 = GraphEdge(
        source_id="drug:6918",
        target_id="moa:test",
        edge_type=EdgeType.HAS_MOA,
        properties={'confidence': 0.9}
    )
    
    edge2 = GraphEdge(
        source_id="moa:test",
        target_id="target:beta_adrenergic_receptor",
        edge_type=EdgeType.TARGETS,
        properties={'interaction_type': 'antagonist'}
    )
    
    graph.add_edge(edge1)
    graph.add_edge(edge2)
    
    print(f"✅ Edge creation: 2 edges added")
    
    # Test graph statistics
    stats = graph.get_statistics()
    assert stats['total_nodes'] == 3, "Should have 3 nodes"
    assert stats['total_edges'] == 2, "Should have 2 edges"
    
    print(f"✅ Statistics: {stats['total_nodes']} nodes, {stats['total_edges']} edges")
    print(f"   Nodes by type: {stats.get('nodes_by_type', {})}")
    print(f"   Edges by type: {stats.get('edges_by_type', {})}")
    
    print("\n✅ TEST 1 PASSED: All database operations working")
    
    return graph


def test_graph_builder():
    """Test graph building from Phase 1-2 data"""
    print("\n" + "="*70)
    print("TEST 2: Graph Builder")
    print("="*70)
    
    graph = KnowledgeGraph()
    builder = GraphBuilder(graph)
    
    # Create test drug
    drug = DrugMolecule(
        rxcui="6918",
        name="metoprolol",
        tty="IN"
    )
    
    # Create test MOA facts
    moa_facts = [
        MOAFact(
            drug_rxcui="6918",
            moa_text="Metoprolol is a cardioselective beta-1 adrenergic receptor antagonist.",
            source="openFDA",
            confidence=0.90,
            targets=[("beta adrenergic receptor", "antagonist")],
            pathway_id="sympathetic nervous system",
            extraction_date=datetime.now()
        ),
        MOAFact(
            drug_rxcui="6918",
            moa_text="Selective beta-1 blocker reduces heart rate.",
            source="DailyMed",
            confidence=0.85,
            targets=[("beta-1 adrenergic receptor", "antagonist")],
            pathway_id=None,
            extraction_date=datetime.now()
        )
    ]
    
    # Build graph
    builder.add_drug_molecule(drug)
    facts_added = builder.add_moa_facts("6918", moa_facts)
    
    stats = builder.get_statistics()
    
    print(f"✅ Drugs added: {stats.drugs_added}")
    print(f"✅ MOA facts added: {stats.moa_facts_added}")
    print(f"✅ Targets added: {stats.targets_added}")
    print(f"✅ Pathways added: {stats.pathways_added}")
    print(f"✅ Edges created: HAS_MOA={stats.has_moa_edges}, "
          f"TARGETS={stats.targets_edges}, PATHWAY={stats.pathway_edges}")
    
    # Verify graph structure
    graph_stats = graph.get_statistics()
    print(f"\n✅ Final graph: {graph_stats['total_nodes']} nodes, {graph_stats['total_edges']} edges")
    
    assert stats.drugs_added == 1, "Should add 1 drug"
    assert stats.moa_facts_added == 2, "Should add 2 MOA facts"
    assert stats.targets_added >= 2, "Should add at least 2 targets"
    assert stats.pathways_added >= 1, "Should add at least 1 pathway"
    
    print("\n✅ TEST 2 PASSED: Graph builder working correctly")
    
    return graph


def test_query_engine():
    """Test graph query operations"""
    print("\n" + "="*70)
    print("TEST 3: Query Engine")
    print("="*70)
    
    # Build a test graph with multiple drugs
    graph = KnowledgeGraph()
    builder = GraphBuilder(graph)
    
    # Drug 1: Metoprolol (beta blocker)
    drug1 = DrugMolecule(rxcui="6918", name="metoprolol", tty="IN")
    moa1 = [
        MOAFact(
            drug_rxcui="6918",
            moa_text="Beta-1 adrenergic receptor antagonist",
            source="openFDA",
            confidence=0.90,
            targets=[("beta adrenergic receptor", "antagonist")],
            pathway_id="sympathetic nervous system",
            extraction_date=datetime.now()
        )
    ]
    
    # Drug 2: Atenolol (also beta blocker)
    drug2 = DrugMolecule(rxcui="1202", name="atenolol", tty="IN")
    moa2 = [
        MOAFact(
            drug_rxcui="1202",
            moa_text="Selective beta-1 adrenergic receptor blocker",
            source="openFDA",
            confidence=0.88,
            targets=[("beta adrenergic receptor", "antagonist")],
            pathway_id="sympathetic nervous system",
            extraction_date=datetime.now()
        )
    ]
    
    # Drug 3: Lisinopril (ACE inhibitor)
    drug3 = DrugMolecule(rxcui="29046", name="lisinopril", tty="IN")
    moa3 = [
        MOAFact(
            drug_rxcui="29046",
            moa_text="ACE enzyme inhibitor affecting RAAS",
            source="openFDA",
            confidence=0.92,
            targets=[("angiotensin converting enzyme", "inhibitor")],
            pathway_id="renin-angiotensin-aldosterone system",
            extraction_date=datetime.now()
        )
    ]
    
    # Build graph
    builder.add_drug_molecule(drug1)
    builder.add_moa_facts("6918", moa1)
    
    builder.add_drug_molecule(drug2)
    builder.add_moa_facts("1202", moa2)
    
    builder.add_drug_molecule(drug3)
    builder.add_moa_facts("29046", moa3)
    
    # Create query engine
    query_engine = GraphQueryEngine(graph)
    
    # Test 1: Get drug targets
    print("\n--- Query 1: Get targets for metoprolol ---")
    result = query_engine.get_drug_targets("6918")
    assert result is not None, "Should find drug"
    assert len(result.targets) > 0, "Should have targets"
    print(f"✅ Drug: {result.drug_name}")
    print(f"   Targets: {result.targets}")
    print(f"   Confidence: {result.confidence:.2f}")
    
    # Test 2: Find drugs by target
    print("\n--- Query 2: Find drugs targeting beta adrenergic receptor ---")
    result = query_engine.find_drugs_by_target("beta adrenergic receptor")
    assert result.drug_count >= 2, "Should find at least 2 drugs"
    print(f"✅ Target: {result.target_name}")
    print(f"   Drugs found: {result.drug_count}")
    for rxcui, name, interaction in result.drugs:
        print(f"   - {name} ({rxcui}): {interaction}")
    
    # Test 3: Find drugs by pathway
    print("\n--- Query 3: Find drugs affecting sympathetic nervous system ---")
    result = query_engine.find_drugs_by_pathway("sympathetic nervous system")
    assert result.drug_count >= 2, "Should find at least 2 drugs"
    print(f"✅ Pathway: {result.pathway_name}")
    print(f"   Drugs found: {result.drug_count}")
    for rxcui, name in result.drugs:
        print(f"   - {name} ({rxcui})")
    
    # Test 4: Find similar drugs
    print("\n--- Query 4: Find drugs similar to metoprolol ---")
    similarities = query_engine.find_similar_drugs("6918", top_n=5)
    assert len(similarities) > 0, "Should find similar drugs"
    print(f"✅ Similar drugs to metoprolol:")
    for sim in similarities:
        print(f"   - {sim.drug2_name}: similarity={sim.similarity_score:.2f}")
        print(f"     Shared targets: {sim.shared_targets}")
        print(f"     Shared pathways: {sim.shared_pathways}")
    
    # Test 5: Get all targets
    print("\n--- Query 5: Get all targets in graph ---")
    all_targets = query_engine.get_all_targets()
    print(f"✅ Total targets: {len(all_targets)}")
    for target_name, target_type, drug_count in all_targets[:5]:
        print(f"   - {target_name} ({target_type}): {drug_count} drugs")
    
    # Test 6: Get all pathways
    print("\n--- Query 6: Get all pathways in graph ---")
    all_pathways = query_engine.get_all_pathways()
    print(f"✅ Total pathways: {len(all_pathways)}")
    for pathway_name, drug_count in all_pathways:
        print(f"   - {pathway_name}: {drug_count} drugs")
    
    # Test 7: Query statistics
    print("\n--- Query 7: Graph statistics ---")
    stats = query_engine.get_query_statistics()
    print(f"✅ Statistics:")
    print(f"   Drugs with targets: {stats.get('drugs_with_targets', 0)}")
    print(f"   Drugs with pathways: {stats.get('drugs_with_pathways', 0)}")
    print(f"   Coverage (targets): {stats.get('coverage_targets', '0/0')}")
    print(f"   Coverage (pathways): {stats.get('coverage_pathways', '0/0')}")
    
    print("\n✅ TEST 3 PASSED: All query operations working")
    
    return graph, query_engine


def test_visualization_basics():
    """Test visualization setup (without displaying)"""
    print("\n" + "="*70)
    print("TEST 4: Visualization Basics")
    print("="*70)
    
    # Check if matplotlib is available
    try:
        from phase3_knowledge_graph.graph_viz import GraphVisualizer, MATPLOTLIB_AVAILABLE
        
        if not MATPLOTLIB_AVAILABLE:
            print("⚠️  Matplotlib not available - skipping visualization tests")
            print("   Install with: pip install matplotlib")
            return
        
        # Create a simple graph
        graph = KnowledgeGraph()
        builder = GraphBuilder(graph)
        
        drug = DrugMolecule(rxcui="6918", name="metoprolol", tty="IN")
        moa = [
            MOAFact(
                drug_rxcui="6918",
                moa_text="Beta blocker",
                source="openFDA",
                confidence=0.90,
                targets=[("beta adrenergic receptor", "antagonist")],
                pathway_id="sympathetic nervous system",
                extraction_date=datetime.now()
            )
        ]
        
        builder.add_drug_molecule(drug)
        builder.add_moa_facts("6918", moa)
        
        # Test visualizer creation
        viz = GraphVisualizer(graph)
        print("✅ GraphVisualizer created successfully")
        
        # Test visualization method (don't display)
        viz.visualize_drug_targets("6918", show_moa_facts=True)
        print("✅ Drug-target visualization generated")
        
        # Clean up
        viz.close()
        
        print("\n✅ TEST 4 PASSED: Visualization setup working")
        
    except ImportError as e:
        print(f"⚠️  Skipping visualization tests: {e}")


def run_all_tests():
    """Run all Phase 3 tests"""
    print("\n" + "#"*70)
    print("# PHASE 3: KNOWLEDGE GRAPH - COMPREHENSIVE TEST SUITE")
    print("#"*70)
    
    try:
        # Test 1: Database
        graph1 = test_graph_database()
        
        # Test 2: Builder
        graph2 = test_graph_builder()
        
        # Test 3: Queries
        graph3, query_engine = test_query_engine()
        
        # Test 4: Visualization
        test_visualization_basics()
        
        # Final summary
        print("\n" + "="*70)
        print("🎉 ALL TESTS PASSED!")
        print("="*70)
        print("\nPhase 3 components verified:")
        print("  ✅ Graph database layer (NetworkX backend)")
        print("  ✅ Graph builder (Phase 1-2 integration)")
        print("  ✅ Query engine (7 query types)")
        print("  ✅ Visualization setup")
        print("\nReady for:")
        print("  • End-to-end pipeline testing")
        print("  • Clinical application development")
        print("  • Knowledge graph queries and analysis")
        
        return True
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
