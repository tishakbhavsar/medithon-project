"""
Test searching scraped CDSCO data in vector database
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag_agent import RAGAgent


def test_cdsco_search():
    """Test searching CDSCO regulatory data"""
    print("="*70)
    print("  TESTING SCRAPED CDSCO DATA SEARCH")
    print("="*70)
    
    rag = RAGAgent()
    
    # Get database stats
    stats = rag.get_database_stats()
    print(f"\nVector Database Stats:")
    print(f"  Regulatory: {stats.get('regulatory', 0)} documents")
    print(f"  Total: {stats['total_documents']} documents")
    
    # Test queries
    queries = [
        "What new drugs have been approved recently?",
        "Show me information about drug manufacturers",
        "What are the approved FDC drugs?",
        "Tell me about drug approval process",
        "Which drugs are in Schedule H?"
    ]
    
    for i, query in enumerate(queries, 1):
        print(f"\n{'-'*70}")
        print(f"Query {i}: {query}")
        print('-'*70)
        
        results = rag.semantic_search(
            query,
            collection_name='regulatory',
            n_results=3
        )
        
        if results:
            for j, result in enumerate(results, 1):
                # Handle both dict and object formats
                if isinstance(result, dict):
                    content = result.get('document', result.get('content', ''))
                    metadata = result.get('metadata', {})
                    score = result.get('distance', result.get('score', 0))
                else:
                    content = getattr(result, 'document', getattr(result, 'content', ''))
                    metadata = getattr(result, 'metadata', {})
                    score = getattr(result, 'distance', getattr(result, 'score', 0))
                
                # Convert distance to similarity score
                similarity = (1 - score) if score < 1 else score
                
                print(f"\n  Result {j} ({similarity:.1%} relevance):")
                print(f"    Source: {metadata.get('source', 'Unknown')}")
                print(f"    Type: {metadata.get('type', 'Unknown')}")
                print(f"    Content: {content[:200]}...")
        else:
            print("  No results found")
    
    print(f"\n{'='*70}")
    print("✓ CDSCO data search test complete!")
    print(f"{'='*70}")


if __name__ == "__main__":
    test_cdsco_search()
