"""
Test the enhanced RAG with newly ingested guidelines
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag_agent import RAGAgent


def test_guideline_search():
    """Test searching the newly ingested clinical guidelines"""
    
    print("="*70)
    print("  TESTING ENHANCED RAG WITH CLINICAL GUIDELINES")
    print("="*70)
    
    # Initialize RAG
    print("\nInitializing RAG agent...")
    rag = RAGAgent()
    
    # Check stats
    stats = rag.get_database_stats()
    print(f"\nDatabase stats:")
    for collection, count in stats.items():
        if collection != 'total_documents':
            print(f"  {collection}: {count} documents")
    print(f"  TOTAL: {stats['total_documents']} documents")
    
    # Test queries on guidelines
    test_queries = [
        {
            'query': "What is the first-line therapy for Type 2 diabetes?",
            'collection': 'guidelines',
            'n_results': 3
        },
        {
            'query': "What are the HbA1c targets for diabetes management?",
            'collection': 'guidelines',
            'n_results': 3
        },
        {
            'query': "When should insulin be started in Type 2 diabetes?",
            'collection': 'guidelines',
            'n_results': 3
        },
        {
            'query': "What are second-line diabetes medications?",
            'collection': 'guidelines',
            'n_results': 3
        },
        {
            'query': "diabetes lifestyle modifications diet exercise",
            'collection': 'guidelines',
            'n_results': 3
        }
    ]
    
    for i, test in enumerate(test_queries, 1):
        print(f"\n{'='*70}")
        print(f"Query {i}: {test['query']}")
        print('='*70)
        
        results = rag.semantic_search(
            query=test['query'],
            collection_name=test['collection'],
            n_results=test['n_results']
        )
        
        if results:
            for j, result in enumerate(results, 1):
                print(f"\nResult {j} (Relevance: {(1 - result['distance']):.1%}):")
                print(f"  Source: {result['metadata'].get('file_name', 'Unknown')}")
                print(f"  Section: {result['metadata'].get('section', 'N/A')}")
                print(f"  Page: {result['metadata'].get('page', 'N/A')}")
                print(f"  Content: {result['document'][:300]}...")
        else:
            print("  No results found")
    
    # Test cross-collection search
    print(f"\n{'='*70}")
    print("Cross-Collection Search: 'metformin diabetes'")
    print('='*70)
    
    all_results = rag.search_all_collections("metformin diabetes treatment", 2)
    
    for collection, results in all_results.items():
        print(f"\n  {collection.upper()}:")
        for result in results:
            name = result['metadata'].get('name') or result['metadata'].get('title') or result['metadata'].get('section', 'Unknown')
            print(f"    - {name} (Relevance: {(1 - result['distance']):.1%})")
            print(f"      {result['document'][:150]}...")
    
    print("\n" + "="*70)
    print("✓ Enhanced RAG testing complete!")
    print("="*70)


if __name__ == "__main__":
    test_guideline_search()
