"""
Quick two-agent demo - simplified test
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag_agent import RAGAgent

def main():
    print("="*70)
    print("  QUICK RAG AGENT TEST")
    print("="*70)
    
    # Initialize RAG Agent
    print("\nInitializing RAG Agent...")
    rag = RAGAgent()
    
    # Check if database exists
    stats = rag.get_database_stats()
    print(f"\nDatabase stats: {stats}")
    
    # If empty, build it
    if stats['total_documents'] == 0:
        print("\nBuilding vector database...")
        rag.build_vector_database_from_kg(
            "../data/knowledge_graph_nodes.json",
            "../data/knowledge_graph_edges.json"
        )
        stats = rag.get_database_stats()
    
    print(f"\n✓ Vector Database Ready: {stats['total_documents']} documents")
    
    # Test queries
    test_queries = [
        ("What is Metformin?", 'drugs'),
        ("diabetes treatment guidelines", 'guidelines'),
        ("hypertension clinical trials", 'trials'),
    ]
    
    for query, collection in test_queries:
        print(f"\n{'='*70}")
        print(f"Query: {query}")
        print(f"Collection: {collection}")
        print('='*70)
        
        results = rag.semantic_search(query, collection, n_results=2)
        
        for i, result in enumerate(results, 1):
            name = result['metadata'].get('name') or result['metadata'].get('title', 'Unknown')
            print(f"\n{i}. {name}")
            print(f"   Relevance: {(1 - result['distance']):.1%}")
            print(f"   {result['document'][:200]}...")
    
    print("\n" + "="*70)
    print("✓ RAG Agent working successfully!")
    print("="*70)


if __name__ == "__main__":
    main()
