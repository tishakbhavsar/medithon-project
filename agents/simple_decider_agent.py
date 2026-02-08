"""
Simple Decider Agent - Works with flat JSON structure
Demonstrates intelligent query routing between RAG and Graph
"""

import json
import re
from typing import Dict, List
from rag_agent import RAGAgent

class SimpleDeciderAgent:
    """
    Simplified Decider Agent that routes queries to RAG or direct lookups
    """
    
    def __init__(self, kg_nodes_path: str, rag_agent: RAGAgent):
        """Initialize with knowledge graph and RAG agent"""
        print("=== INITIALIZING SIMPLE DECIDER AGENT ===")
        
        # Load knowledge graph nodes
        with open(kg_nodes_path, 'r') as f:
            self.nodes = json.load(f)
        
        print(f"✓ Loaded {len(self.nodes)} nodes")
        
        # Store RAG agent
        self.rag = rag_agent
        print("✓ RAG agent connected")
        
        # Build indexes for fast lookup
        self.drugs = {n['id']: n for n in self.nodes if n.get('node_type') == 'Drug'}
        self.guidelines = {n['id']: n for n in self.nodes if n.get('node_type') == 'ClinicalGuideline'}
        self.trials = {n['id']: n for n in self.nodes if n.get('node_type') == 'ClinicalTrial'}
        
        print(f"✓ Indexed: {len(self.drugs)} drugs, {len(self.guidelines)} guidelines, {len(self.trials)} trials")
    
    def process_query(self, query: str) -> Dict:
        """Process user query and return appropriate results"""
        print(f"\n{'='*70}")
        print(f"QUERY: {query}")
        print(f"{'='*70}")
        
        query_lower = query.lower()
        
        # Determine strategy
        strategy = self._determine_strategy(query_lower)
        print(f"\n📊 Strategy: {strategy}")
        
        if strategy == 'semantic':
            return self._handle_semantic(query)
        elif strategy == 'pricing':
            return self._handle_pricing(query_lower)
        elif strategy == 'nlem':
            return self._handle_nlem()
        elif strategy == 'drug_info':
            return self._handle_drug_info(query_lower)
        else:
            return self._handle_hybrid(query)
    
    def _determine_strategy(self, query_lower: str) -> str:
        """Determine which strategy to use"""
        if any(word in query_lower for word in ['cheap', 'cost', 'price', 'expensive']):
            return 'pricing'
        elif 'nlem' in query_lower or 'essential' in query_lower:
            return 'nlem'
        elif any(word in query_lower for word in ['what is', 'tell me about', 'explain', 'mechanism', 'how does']):
            # Check if asking about specific drug
            for drug_name in self.drugs.keys():
                if drug_name.lower() in query_lower:
                    return 'drug_info'
            return 'semantic'
        else:
            return 'hybrid'
    
    def _handle_semantic(self, query: str) -> Dict:
        """Handle semantic search queries"""
        print("🔍 Using: Semantic Search (RAG)")
        
        # Search all collections
        results = self.rag.search_all_collections(query, n_results_per_collection=3)
        
        return {
            'strategy': 'semantic',
            'query': query,
            'results': results
        }
    
    def _handle_pricing(self, query_lower: str) -> Dict:
        """Handle pricing queries"""
        print("💰 Using: Pricing Analysis (Direct Lookup)")
        
        # Find drugs with pricing
        drugs_with_pricing = []
        for drug_id, drug in self.drugs.items():
            if drug.get('jan_aushadhi_price'):
                mrp = drug.get('mrp_inr', 0)
                ja = drug.get('jan_aushadhi_price', 0)
                savings = ((mrp - ja) / mrp * 100) if mrp > 0 else 0
                
                drugs_with_pricing.append({
                    'name': drug.get('inn', drug_id),
                    'mrp': mrp,
                    'jan_aushadhi': ja,
                    'savings_percent': round(savings, 1),
                    'class': drug.get('therapeutic_class')
                })
        
        # Sort by cheapest or best savings
        if 'cheap' in query_lower:
            drugs_with_pricing.sort(key=lambda x: x['jan_aushadhi'])
        else:
            drugs_with_pricing.sort(key=lambda x: x['savings_percent'], reverse=True)
        
        return {
            'strategy': 'pricing',
            'query': query_lower,
            'results': drugs_with_pricing[:5]
        }
    
    def _handle_nlem(self) -> Dict:
        """Handle NLEM queries"""
        print("📋 Using: NLEM Filter (Direct Lookup)")
        
        nlem_drugs = []
        for drug_id, drug in self.drugs.items():
            if drug.get('nlem_listed'):
                nlem_drugs.append({
                    'name': drug.get('inn', drug_id),
                    'class': drug.get('therapeutic_class'),
                    'mrp': drug.get('mrp_inr'),
                    'jan_aushadhi': drug.get('jan_aushadhi_price')
                })
        
        return {
            'strategy': 'nlem',
            'query': 'NLEM essential medicines',
            'results': nlem_drugs
        }
    
    def _handle_drug_info(self, query_lower: str) -> Dict:
        """Handle specific drug information queries"""
        print("💊 Using: Drug Lookup + Semantic Context")
        
        # Find mentioned drug
        mentioned_drug = None
        for drug_name in self.drugs.keys():
            if drug_name.lower() in query_lower:
                mentioned_drug = drug_name
                break
        
        if not mentioned_drug:
            return self._handle_semantic(query_lower)
        
        # Get drug details
        drug = self.drugs[mentioned_drug]
        
        # Also get semantic context from RAG
        rag_results = self.rag.semantic_search(mentioned_drug, 'drugs', n_results=1)
        
        return {
            'strategy': 'drug_info',
            'query': query_lower,
            'drug_details': drug,
            'semantic_context': rag_results[0] if rag_results else None
        }
    
    def _handle_hybrid(self, query: str) -> Dict:
        """Handle hybrid queries"""
        print("🔄 Using: Hybrid (RAG + Direct Lookup)")
        
        # Use RAG for context
        rag_results = self.rag.search_all_collections(query, n_results_per_collection=2)
        
        # Also provide some structured data
        sample_drugs = list(self.drugs.values())[:5]
        
        return {
            'strategy': 'hybrid',
            'query': query,
            'semantic_results': rag_results,
            'sample_drugs': [{'name': d.get('inn', d['id']), 'class': d.get('therapeutic_class')} for d in sample_drugs]
        }
    
    def format_response(self, response: Dict) -> str:
        """Format response for display"""
        lines = []
        lines.append(f"\n{'='*70}")
        lines.append(f"RESPONSE")
        lines.append(f"Strategy: {response['strategy'].upper()}")
        lines.append(f"{'='*70}\n")
        
        if response['strategy'] == 'semantic':
            for collection, results in response['results'].items():
                lines.append(f"\n📚 {collection.upper()}:")
                for i, result in enumerate(results, 1):
                    name = result['metadata'].get('name') or result['metadata'].get('title', 'Unknown')
                    relevance = (1 - result['distance']) * 100
                    lines.append(f"  {i}. {name} (relevance: {relevance:.1f}%)")
                    lines.append(f"     {result['document'][:150]}...")
        
        elif response['strategy'] == 'pricing':
            lines.append("💰 PRICING ANALYSIS:\n")
            for i, drug in enumerate(response['results'], 1):
                lines.append(f"  {i}. {drug['name']} ({drug['class']})")
                lines.append(f"     MRP: Rs.{drug['mrp']:.2f} | Jan Aushadhi: Rs.{drug['jan_aushadhi']:.2f}")
                lines.append(f"     Savings: {drug['savings_percent']:.1f}%\n")
        
        elif response['strategy'] == 'nlem':
            lines.append("📋 NLEM ESSENTIAL MEDICINES:\n")
            for i, drug in enumerate(response['results'], 1):
                ja_price = f"Rs.{drug['jan_aushadhi']:.2f}" if drug['jan_aushadhi'] else "N/A"
                lines.append(f"  {i}. {drug['name']} ({drug['class']})")
                lines.append(f"     Jan Aushadhi: {ja_price}\n")
        
        elif response['strategy'] == 'drug_info':
            drug = response['drug_details']
            lines.append(f"💊 DRUG INFORMATION:\n")
            lines.append(f"  Name: {drug.get('inn', drug['id'])}")
            lines.append(f"  Class: {drug.get('therapeutic_class', 'Unknown')}")
            lines.append(f"  RxCUI: {drug.get('rxcui', 'N/A')}")
            if drug.get('mrp_inr'):
                lines.append(f"  MRP: Rs.{drug['mrp_inr']}")
            if drug.get('jan_aushadhi_price'):
                lines.append(f"  Jan Aushadhi: Rs.{drug['jan_aushadhi_price']}")
            if drug.get('nlem_listed'):
                lines.append(f"  ✓ NLEM Listed")
            
            if response.get('semantic_context'):
                lines.append(f"\n  Context: {response['semantic_context']['document'][:200]}...")
        
        elif response['strategy'] == 'hybrid':
            lines.append("🔄 HYBRID RESULTS:\n")
            lines.append("Semantic Results:")
            for collection, results in response['semantic_results'].items():
                lines.append(f"  {collection}: {len(results)} results")
            lines.append(f"\nSample Drugs: {', '.join([d['name'] for d in response['sample_drugs'][:3]])}")
        
        return "\n".join(lines)


if __name__ == "__main__":
    # Initialize RAG agent
    print("Initializing RAG Agent...")
    rag = RAGAgent()
    
    # Check if DB exists
    stats = rag.get_database_stats()
    if stats['total_documents'] == 0:
        print("Building vector database...")
        rag.build_vector_database_from_kg(
            "../data/knowledge_graph_nodes.json",
            "../data/knowledge_graph_edges.json"
        )
    
    # Initialize decider
    decider = SimpleDeciderAgent(
        kg_nodes_path="../data/knowledge_graph_nodes.json",
        rag_agent=rag
    )
    
    # Test queries
    test_queries = [
        "What is Metformin?",
        "What's the cheapest diabetes medication?",
        "Show me NLEM essential medicines",
        "Tell me about diabetes treatment guidelines",
        "What drugs are available for hypertension?",
    ]
    
    for query in test_queries:
        response = decider.process_query(query)
        formatted = decider.format_response(response)
        print(formatted)
        print("\n" + "-"*70 + "\n")
