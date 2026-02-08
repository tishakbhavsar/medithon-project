"""
Demo - Two-Agent System
Demonstrates RAG Agent + Decider Agent working together
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rag_agent import RAGAgent
from decider_agent import DeciderAgent

def main():
    print("="*70)
    print("  TWO-AGENT MEDICAL KNOWLEDGE SYSTEM DEMO")
    print("  RAG Agent + Decider Agent")
    print("="*70)
    
    # Step 1: Initialize RAG Agent and build vector database
    print("\n[STEP 1] Initializing RAG Agent...")
    rag = RAGAgent()
    
    # Check if vector DB needs to be built
    stats = rag.get_database_stats()
    if stats['total_documents'] == 0:
        print("\n[STEP 2] Building Vector Database from Knowledge Graph...")
        rag.build_vector_database_from_kg(
            "../data/knowledge_graph_nodes.json",
            "../data/knowledge_graph_edges.json"
        )
    else:
        print(f"\n[STEP 2] Vector database already exists ({stats['total_documents']} documents)")
    
    # Step 3: Initialize Decider Agent
    print("\n[STEP 3] Initializing Decider Agent...")
    decider = DeciderAgent(
        kg_nodes_path="../data/knowledge_graph_nodes.json",
        kg_edges_path="../data/knowledge_graph_edges.json",
        rag_agent=rag
    )
    
    print("\n✓ System Ready!")
    
    # Step 4: Demo queries
    print("\n" + "="*70)
    print("  DEMONSTRATION QUERIES")
    print("="*70)
    
    demo_queries = [
        {
            'query': "What is Metformin and how does it work for diabetes?",
            'description': "Semantic search - conceptual question about drug mechanism"
        },
        {
            'query': "What's the cheapest medication for type 2 diabetes?",
            'description': "Structured query - pricing comparison"
        },
        {
            'query': "Which insurance plans cover Atorvastatin?",
            'description': "Structured query - insurance coverage"
        },
        {
            'query': "What's the best evidence-based treatment for high blood pressure?",
            'description': "Clinical decision support - recommendations with evidence"
        },
        {
            'query': "Can I take Ibuprofen and Diclofenac together?",
            'description': "Interaction check - safety query"
        },
        {
            'query': "Tell me about ICMR guidelines for diabetes management",
            'description': "Hybrid - guideline search (semantic + structured)"
        },
        {
            'query': "What are the NLEM essential medicines for cardiovascular disease?",
            'description': "Structured query - NLEM filtering"
        },
        {
            'query': "Explain the mechanism of action of statins",
            'description': "Semantic search - detailed explanation"
        },
    ]
    
    for i, demo in enumerate(demo_queries, 1):
        print(f"\n{'='*70}")
        print(f"DEMO QUERY #{i}: {demo['description']}")
        print(f"{'='*70}")
        
        # Route query through decider agent
        response = decider.route_query(demo['query'])
        
        # Format and display response
        formatted = decider.format_response(response)
        print(formatted)
        
        # Pause between queries for readability
        if i < len(demo_queries):
            print("\n[Press Enter to continue to next query...]")
            # input()  # Uncomment for interactive mode
    
    # Step 5: Interactive mode
    print("\n" + "="*70)
    print("  INTERACTIVE MODE")
    print("="*70)
    print("\nYou can now ask your own questions!")
    print("Type 'quit' or 'exit' to end the session.\n")
    
    while True:
        try:
            user_query = input("\n🔍 Your Question: ").strip()
            
            if user_query.lower() in ['quit', 'exit', 'q']:
                print("\nThank you for using the Medical Knowledge System!")
                break
            
            if not user_query:
                continue
            
            # Route query
            response = decider.route_query(user_query)
            
            # Display formatted response
            formatted = decider.format_response(response)
            print(formatted)
            
        except KeyboardInterrupt:
            print("\n\nSession ended.")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            continue


if __name__ == "__main__":
    main()
