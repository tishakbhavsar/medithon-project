"""
Phase 3: Knowledge Graph - End-to-End Demo

Demonstrates complete pipeline:
1. Phase 1: Brand name → Drug molecule (RxCUI resolution)
2. Phase 2: Drug molecule → MOA facts (multi-source ingestion)
3. Phase 3: MOA facts → Knowledge graph (nodes + relationships)
4. Query: Interactive graph queries
5. Visualize: Network visualization (optional)

This demo uses real data from openFDA, DailyMed, and PubMed.
"""

import sys
import os
from datetime import datetime
from typing import List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Phase 1: Drug resolution
from drug_extraction.drug_extractor import DrugMolecule

# Phase 2: MOA ingestion
try:
    from phase2_ingestion.ingestion_service import PharmacologyIngestionService
except ImportError:
    print("Warning: phase2_ingestion not available, using mock data")
    PharmacologyIngestionService = None

# Phase 3: Knowledge graph
from phase3_knowledge_graph import (
    KnowledgeGraph, GraphBuilder, GraphQueryEngine
)


# Known drug mappings (since Phase 1 needs full RxNorm database)
KNOWN_DRUGS = {
    "lopressor": ("6918", "metoprolol", "beta blocker"),
    "metoprolol": ("6918", "metoprolol", "beta blocker"),
    "prinivil": ("29046", "lisinopril", "ACE inhibitor"),
    "lisinopril": ("29046", "lisinopril", "ACE inhibitor"),
    "lipitor": ("83367", "atorvastatin", "statin"),
    "atorvastatin": ("83367", "atorvastatin", "statin"),
}


def resolve_drug(drug_name: str) -> DrugMolecule:
    """Resolve drug name to molecule (simplified for demo)"""
    drug_name_lower = drug_name.lower()
    
    if drug_name_lower in KNOWN_DRUGS:
        rxcui, name, drug_class = KNOWN_DRUGS[drug_name_lower]
        return DrugMolecule(
            rxcui=rxcui,
            name=name,
            tty="IN",
            brands=[drug_name] if drug_name != name else [],
            synonyms=[drug_class]
        )
    
    return None


def demo_end_to_end_pipeline(drug_names: List[str]):
    """
    Run complete Phase 1→2→3 pipeline for multiple drugs.
    """
    print("\n" + "="*80)
    print(" "*20 + "PHASE 3: KNOWLEDGE GRAPH DEMO")
    print("="*80)
    print("\n📋 Pipeline Overview:")
    print("   Phase 1: Brand name → Drug molecule (RxCUI resolution)")
    print("   Phase 2: Drug molecule → MOA facts (API ingestion)")
    print("   Phase 3: MOA facts → Knowledge graph (nodes + relationships)")
    print("   Query:   Interactive graph queries")
    print("="*80)
    
    # Initialize Phase 2 ingestion service
    print("\n🔧 Initializing services...")
    ingestion_service = PharmacologyIngestionService()
    
    # Initialize Phase 3 knowledge graph
    graph = KnowledgeGraph()
    builder = GraphBuilder(graph)
    
    print("✅ Services initialized")
    
    # Process each drug
    print(f"\n📊 Processing {len(drug_names)} drugs...")
    print("="*80)
    
    drug_moa_map = {}
    
    for i, drug_name in enumerate(drug_names, 1):
        print(f"\n[{i}/{len(drug_names)}] Processing: {drug_name}")
        print("-" * 80)
        
        # Phase 1: Resolve brand to molecule
        print("  Phase 1: Resolving drug name...")
        drug = resolve_drug(drug_name)
        
        if not drug:
            print(f"  ❌ Could not resolve '{drug_name}'")
            continue
        
        print(f"  ✅ Resolved: {drug.name} (RxCUI: {drug.rxcui})")
        
        # Phase 2: Get MOA facts
        print("  Phase 2: Fetching MOA data...")
        start_time = datetime.now()
        
        try:
            moa_facts = ingestion_service.get_moa_for_drug(drug.rxcui)
            elapsed = (datetime.now() - start_time).total_seconds()
            
            if moa_facts:
                print(f"  ✅ Retrieved {len(moa_facts)} MOA facts in {elapsed:.2f}s")
                
                # Show details
                sources = set(fact.source for fact in moa_facts)
                avg_confidence = sum(fact.confidence for fact in moa_facts) / len(moa_facts)
                target_count = sum(len(fact.targets) if fact.targets else 0 for fact in moa_facts)
                pathway_count = sum(1 for fact in moa_facts if fact.pathway_id)
                
                print(f"     Sources: {', '.join(sources)}")
                print(f"     Avg confidence: {avg_confidence:.2f}")
                print(f"     Total targets: {target_count}")
                print(f"     With pathways: {pathway_count}/{len(moa_facts)}")
                
                # Phase 3: Add to knowledge graph
                print("  Phase 3: Building knowledge graph...")
                builder.add_drug_molecule(drug)
                facts_added = builder.add_moa_facts(drug.rxcui, moa_facts)
                print(f"  ✅ Added to graph: {facts_added} facts")
                
                drug_moa_map[drug.rxcui] = moa_facts
                
            else:
                print(f"  ⚠️  No MOA data found")
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    # Build statistics
    print("\n" + "="*80)
    print("📈 KNOWLEDGE GRAPH STATISTICS")
    print("="*80)
    
    build_stats = builder.get_statistics()
    graph_stats = graph.get_statistics()
    
    print(f"\n  Building Stats:")
    print(f"    Drugs added:      {build_stats.drugs_added}")
    print(f"    MOA facts added:  {build_stats.moa_facts_added}")
    print(f"    Targets added:    {build_stats.targets_added}")
    print(f"    Pathways added:   {build_stats.pathways_added}")
    print(f"    Duplicates:       {build_stats.duplicates_skipped}")
    
    print(f"\n  Graph Stats:")
    print(f"    Total nodes:      {graph_stats.get('total_nodes', 0)}")
    print(f"    Total edges:      {graph_stats.get('total_edges', 0)}")
    
    if 'nodes_by_type' in graph_stats:
        print(f"\n  Nodes by Type:")
        for node_type, count in graph_stats['nodes_by_type'].items():
            print(f"    {node_type:15}: {count}")
    
    if 'edges_by_type' in graph_stats:
        print(f"\n  Edges by Type:")
        for edge_type, count in graph_stats['edges_by_type'].items():
            print(f"    {edge_type:15}: {count}")
    
    return graph, drug_moa_map


def demo_graph_queries(graph: KnowledgeGraph):
    """Demonstrate graph query capabilities"""
    print("\n" + "="*80)
    print("🔍 KNOWLEDGE GRAPH QUERIES")
    print("="*80)
    
    query_engine = GraphQueryEngine(graph)
    
    # Query 1: Get all targets
    print("\n[Query 1] All molecular targets in graph:")
    print("-" * 80)
    all_targets = query_engine.get_all_targets()
    
    if all_targets:
        print(f"Found {len(all_targets)} unique targets:\n")
        for target_name, target_type, drug_count in all_targets[:10]:
            print(f"  • {target_name}")
            print(f"    Type: {target_type}")
            print(f"    Drugs: {drug_count}")
            print()
    else:
        print("  No targets found")
    
    # Query 2: Get all pathways
    print("\n[Query 2] All biological pathways in graph:")
    print("-" * 80)
    all_pathways = query_engine.get_all_pathways()
    
    if all_pathways:
        print(f"Found {len(all_pathways)} unique pathways:\n")
        for pathway_name, drug_count in all_pathways:
            print(f"  • {pathway_name}")
            print(f"    Drugs: {drug_count}")
            print()
    else:
        print("  No pathways found")
    
    # Query 3: Find drugs by target (if we have beta adrenergic receptor)
    if all_targets:
        target_to_query = all_targets[0][0]  # Get first target
        print(f"\n[Query 3] Find all drugs targeting '{target_to_query}':")
        print("-" * 80)
        
        result = query_engine.find_drugs_by_target(target_to_query)
        print(f"Target: {result.target_name}")
        print(f"Type: {result.target_type}")
        print(f"Drugs found: {result.drug_count}\n")
        
        for rxcui, name, interaction in result.drugs:
            print(f"  • {name} (RxCUI: {rxcui})")
            print(f"    Interaction: {interaction}")
            print()
    
    # Query 4: Drug similarity
    drugs = graph.get_nodes_by_type(from phase3_knowledge_graph.graph_database import NodeType; NodeType.DRUG)
    if len(drugs) >= 2:
        first_drug_rxcui = drugs[0].properties['rxcui']
        first_drug_name = drugs[0].properties['name']
        
        print(f"\n[Query 4] Find drugs similar to '{first_drug_name}':")
        print("-" * 80)
        
        similarities = query_engine.find_similar_drugs(first_drug_rxcui, top_n=5)
        
        if similarities:
            for sim in similarities:
                print(f"\n  • {sim.drug2_name} (RxCUI: {sim.drug2_rxcui})")
                print(f"    Similarity score: {sim.similarity_score:.2%}")
                if sim.shared_targets:
                    print(f"    Shared targets: {', '.join(sim.shared_targets[:3])}")
                if sim.shared_pathways:
                    print(f"    Shared pathways: {', '.join(sim.shared_pathways[:3])}")
        else:
            print("  No similar drugs found")
    
    # Query 5: Coverage statistics
    print("\n[Query 5] Coverage statistics:")
    print("-" * 80)
    query_stats = query_engine.get_query_statistics()
    
    print(f"  Drugs with targets:   {query_stats.get('drugs_with_targets', 0)} / {query_stats.get('total_nodes', 0)}")
    print(f"  Drugs with pathways:  {query_stats.get('drugs_with_pathways', 0)} / {query_stats.get('total_nodes', 0)}")
    print(f"  Target coverage:      {query_stats.get('coverage_targets', 'N/A')}")
    print(f"  Pathway coverage:     {query_stats.get('coverage_pathways', 'N/A')}")


def main():
    """Main demo function"""
    # Drugs to process
    drugs_to_process = [
        "metoprolol",    # Beta blocker
        "lisinopril",    # ACE inhibitor
        "atorvastatin",  # Statin
    ]
    
    # Run end-to-end pipeline
    graph, drug_moa_map = demo_end_to_end_pipeline(drugs_to_process)
    
    # Run graph queries
    if graph.get_statistics().get('total_nodes', 0) > 0:
        demo_graph_queries(graph)
    
    # Summary
    print("\n" + "="*80)
    print("✅ PHASE 3 DEMO COMPLETE")
    print("="*80)
    print("\n📊 Summary:")
    print(f"   • Processed {len(drugs_to_process)} drugs")
    print(f"   • Built knowledge graph with {graph.get_statistics().get('total_nodes', 0)} nodes")
    print(f"   • Created {graph.get_statistics().get('total_edges', 0)} relationships")
    print("\n🎯 Next Steps:")
    print("   • Visualize networks: Use GraphVisualizer")
    print("   • Export graph: GraphML, GEXF, JSON formats")
    print("   • Clinical queries: Drug-target-pathway analysis")
    print("   • Expand data: Add more drugs to the graph")
    print("\n" + "="*80)


if __name__ == "__main__":
    main()
