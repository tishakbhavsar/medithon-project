"""
Gemini Decider Agent - Intelligent query routing using Gemini API
Analyzes queries and routes to appropriate data sources
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import google.generativeai as genai
from typing import Dict, List, Optional, Tuple
import json
from rag_agent import RAGAgent
from phase3_knowledge_graph.graph_queries import KnowledgeGraphQueries
from phase3_knowledge_graph.graph_database import GraphDatabase


class GeminiDeciderAgent:
    """
    Intelligent query router using Gemini 1.5 Flash
    Analyzes user queries and determines optimal data sources
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Gemini Decider Agent
        
        Args:
            api_key: Gemini API key (or from GEMINI_API_KEY env var)
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        
        if not self.api_key:
            raise ValueError("Gemini API key required. Set GEMINI_API_KEY environment variable or pass api_key parameter.")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Initialize data sources
        self.rag = RAGAgent()
        self.graph_db = GraphDatabase()
        self.graph_queries = KnowledgeGraphQueries()
        
        print("✓ Gemini Decider Agent initialized")
        print(f"  Model: gemini-1.5-flash")
        print(f"  Available collections: {list(self.rag.collections.keys())}")
    
    def analyze_query(self, query: str) -> Dict:
        """
        Analyze query using Gemini to extract intent and entities
        
        Args:
            query: User query
            
        Returns:
            Analysis dict with intent, entities, and routing strategy
        """
        analysis_prompt = f"""Analyze this medical query and extract structured information.

Query: "{query}"

Return a JSON object with:
1. "intent": Primary intent (one of: drug_info, clinical_guidelines, pricing, insurance, research, drug_interaction, side_effects, dosage, approval_status)
2. "entities": List of medical entities mentioned (drugs, conditions, procedures)
3. "query_type": Type of query (factual, comparison, recommendation, calculation)
4. "complexity": Query complexity (simple, moderate, complex)
5. "required_sources": List of required data sources from: [knowledge_graph, vector_db_drugs, vector_db_guidelines, vector_db_trials, vector_db_regulatory, vector_db_drug_labels, vector_db_research, pricing_db, insurance_db]
6. "confidence": Your confidence in this analysis (0.0-1.0)

Respond with ONLY the JSON object, no other text.
"""
        
        try:
            response = self.model.generate_content(analysis_prompt)
            analysis_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if analysis_text.startswith('```'):
                analysis_text = analysis_text.split('```')[1]
                if analysis_text.startswith('json'):
                    analysis_text = analysis_text[4:]
                analysis_text = analysis_text.strip()
            
            analysis = json.loads(analysis_text)
            
            print(f"\n📊 Query Analysis:")
            print(f"  Intent: {analysis['intent']}")
            print(f"  Entities: {', '.join(analysis['entities'])}")
            print(f"  Required sources: {', '.join(analysis['required_sources'])}")
            print(f"  Confidence: {analysis['confidence']:.1%}")
            
            return analysis
        
        except Exception as e:
            print(f"⚠️  Query analysis failed: {e}")
            # Fallback analysis
            return {
                'intent': 'drug_info',
                'entities': [],
                'query_type': 'factual',
                'complexity': 'simple',
                'required_sources': ['vector_db_drugs', 'knowledge_graph'],
                'confidence': 0.3
            }
    
    def route_query(self, query: str, analysis: Dict) -> Dict[str, List]:
        """
        Route query to appropriate data sources based on analysis
        
        Args:
            query: User query
            analysis: Query analysis from analyze_query
            
        Returns:
            Dict mapping source names to retrieved results
        """
        print(f"\n🔀 Routing Query to Data Sources...")
        
        results = {}
        required_sources = analysis['required_sources']
        
        # Knowledge Graph
        if 'knowledge_graph' in required_sources:
            print("  → Querying Knowledge Graph...")
            entities = analysis['entities']
            if entities:
                for entity in entities[:2]:  # Limit to 2 entities
                    try:
                        paths = self.graph_queries.find_drug_pathways(entity)
                        if paths:
                            results['knowledge_graph'] = paths[:3]
                            print(f"    ✓ Found {len(results['knowledge_graph'])} relationship paths")
                            break
                    except:
                        pass
        
        # Vector DB - Drugs
        if 'vector_db_drugs' in required_sources:
            print("  → Searching Drugs collection...")
            drug_results = self.rag.semantic_search(query, collection_name='drugs', n_results=3)
            if drug_results:
                results['drugs'] = drug_results
                print(f"    ✓ Found {len(drug_results)} drug documents")
        
        # Vector DB - Guidelines
        if 'vector_db_guidelines' in required_sources:
            print("  → Searching Guidelines collection...")
            guideline_results = self.rag.semantic_search(query, collection_name='guidelines', n_results=3)
            if guideline_results:
                results['guidelines'] = guideline_results
                print(f"    ✓ Found {len(guideline_results)} guideline documents")
        
        # Vector DB - Trials
        if 'vector_db_trials' in required_sources:
            print("  → Searching Clinical Trials collection...")
            trial_results = self.rag.semantic_search(query, collection_name='trials', n_results=3)
            if trial_results:
                results['trials'] = trial_results
                print(f"    ✓ Found {len(trial_results)} trial documents")
        
        # Vector DB - Regulatory
        if 'vector_db_regulatory' in required_sources:
            print("  → Searching Regulatory collection...")
            reg_results = self.rag.semantic_search(query, collection_name='regulatory', n_results=3)
            if reg_results:
                results['regulatory'] = reg_results
                print(f"    ✓ Found {len(reg_results)} regulatory documents")
        
        # Vector DB - Drug Labels
        if 'vector_db_drug_labels' in required_sources and 'drug_labels' in self.rag.collections:
            print("  → Searching Drug Labels collection...")
            label_results = self.rag.semantic_search(query, collection_name='drug_labels', n_results=3)
            if label_results:
                results['drug_labels'] = label_results
                print(f"    ✓ Found {len(label_results)} drug label documents")
        
        # Vector DB - Research
        if 'vector_db_research' in required_sources and 'research' in self.rag.collections:
            print("  → Searching Research collection...")
            research_results = self.rag.semantic_search(query, collection_name='research', n_results=3)
            if research_results:
                results['research'] = research_results
                print(f"    ✓ Found {len(research_results)} research articles")
        
        print(f"\n✓ Retrieved from {len(results)} sources")
        return results
    
    def synthesize_response(self, query: str, analysis: Dict, results: Dict) -> str:
        """
        Synthesize final response using Gemini with retrieved data
        
        Args:
            query: User query
            analysis: Query analysis
            results: Retrieved results from various sources
            
        Returns:
            Natural language response
        """
        print(f"\n🤖 Synthesizing Response with Gemini...")
        
        # Prepare context from results
        context_parts = []
        
        for source, data in results.items():
            context_parts.append(f"\n=== {source.upper()} ===")
            
            if source == 'knowledge_graph':
                for i, path in enumerate(data[:3], 1):
                    context_parts.append(f"{i}. {path}")
            else:
                for i, item in enumerate(data[:3], 1):
                    if isinstance(item, dict):
                        # Handle dict format
                        doc = item.get('document', item.get('content', ''))
                        meta = item.get('metadata', {})
                    else:
                        # Handle object format
                        doc = getattr(item, 'document', getattr(item, 'content', ''))
                        meta = getattr(item, 'metadata', {})
                    
                    context_parts.append(f"\n{i}. {doc[:300]}")
                    if meta:
                        context_parts.append(f"   Source: {meta.get('source', 'Unknown')}")
        
        context = '\n'.join(context_parts)
        
        synthesis_prompt = f"""You are a medical information assistant. Answer this query using the provided context.

Query: "{query}"

Query Analysis:
- Intent: {analysis['intent']}
- Entities: {', '.join(analysis['entities'])}
- Complexity: {analysis['complexity']}

Retrieved Context:
{context}

Instructions:
1. Provide a clear, accurate answer based on the context
2. Cite sources when making specific claims
3. If information is insufficient, acknowledge limitations
4. Use medical terminology appropriately but explain complex terms
5. Format response in clear paragraphs
6. If discussing drugs, mention both generic and brand names when available

Response:
"""
        
        try:
            response = self.model.generate_content(synthesis_prompt)
            answer = response.text.strip()
            
            print("✓ Response generated")
            return answer
        
        except Exception as e:
            print(f"⚠️  Response synthesis failed: {e}")
            return f"I found relevant information from {len(results)} sources, but couldn't synthesize a complete response. Please try rephrasing your query."
    
    def answer_query(self, query: str) -> Dict:
        """
        Complete query processing pipeline
        
        Args:
            query: User query
            
        Returns:
            Dict with analysis, sources, and final answer
        """
        print("="*70)
        print(f"🔍 Processing Query: {query}")
        print("="*70)
        
        # Step 1: Analyze query
        analysis = self.analyze_query(query)
        
        # Step 2: Route to data sources
        results = self.route_query(query, analysis)
        
        # Step 3: Synthesize response
        answer = self.synthesize_response(query, analysis, results)
        
        return {
            'query': query,
            'analysis': analysis,
            'sources_used': list(results.keys()),
            'num_results': sum(len(v) for v in results.values()),
            'answer': answer
        }


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Gemini Decider Agent")
    parser.add_argument('query', nargs='?', help='Query to process')
    parser.add_argument('--demo', action='store_true', help='Run demo queries')
    parser.add_argument('--api-key', help='Gemini API key')
    
    args = parser.parse_args()
    
    # Check for API key
    api_key = args.api_key or os.getenv('GEMINI_API_KEY')
    
    if not api_key:
        print("="*70)
        print("⚠️  GEMINI API KEY REQUIRED")
        print("="*70)
        print("\nTo use this agent, you need a Gemini API key.")
        print("\nSteps:")
        print("1. Visit: https://makersuite.google.com/app/apikey")
        print("2. Create a new API key")
        print("3. Set environment variable:")
        print("   $env:GEMINI_API_KEY='your-api-key-here'")
        print("\nOr pass it directly:")
        print("   python gemini_decider_agent.py --api-key YOUR_KEY 'your query'")
        print("="*70)
        sys.exit(1)
    
    try:
        agent = GeminiDeciderAgent(api_key=api_key)
        
        if args.demo:
            print("\n" + "="*70)
            print("  GEMINI DECIDER AGENT DEMO")
            print("="*70)
            
            demo_queries = [
                "What is the first-line treatment for Type 2 diabetes?",
                "Tell me about metformin side effects",
                "What is the price of insulin in Jan Aushadhi stores?",
                "Has the FDA approved any new diabetes drugs recently?",
                "What are the drug interactions between metformin and lisinopril?"
            ]
            
            for query in demo_queries:
                result = agent.answer_query(query)
                
                print("\n" + "="*70)
                print("📋 ANSWER")
                print("="*70)
                print(result['answer'])
                print(f"\nSources used: {', '.join(result['sources_used'])}")
                print(f"Total results: {result['num_results']}")
                print("\n")
                input("Press Enter for next query...")
        
        elif args.query:
            result = agent.answer_query(args.query)
            
            print("\n" + "="*70)
            print("📋 ANSWER")
            print("="*70)
            print(result['answer'])
            print(f"\nSources used: {', '.join(result['sources_used'])}")
            print(f"Total results: {result['num_results']}")
        
        else:
            print("\nUsage:")
            print("  python gemini_decider_agent.py 'your query here'")
            print("  python gemini_decider_agent.py --demo")
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
