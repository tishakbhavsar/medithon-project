"""
Decider Agent - Orchestrates between RAG and Knowledge Graph queries
Intelligent routing of user queries to appropriate data sources
"""

import json
import re
from typing import Dict, List, Optional, Tuple
import networkx as nx
from rag_agent import RAGAgent

class DeciderAgent:
    """
    Decider Agent that:
    1. Analyzes user queries
    2. Decides whether to use RAG (semantic search) or Graph (structured queries)
    3. Routes queries to appropriate agents
    4. Combines and formats results
    """
    
    def __init__(self, kg_nodes_path: str, kg_edges_path: str, rag_agent: Optional[RAGAgent] = None):
        """
        Initialize Decider Agent
        
        Args:
            kg_nodes_path: Path to knowledge graph nodes
            kg_edges_path: Path to knowledge graph edges
            rag_agent: Optional RAGAgent instance (will create if not provided)
        """
        print("=== INITIALIZING DECIDER AGENT ===")
        
        # Load knowledge graph
        print("Loading knowledge graph...")
        with open(kg_nodes_path, 'r') as f:
            nodes_data = json.load(f)
        with open(kg_edges_path, 'r') as f:
            edges_data = json.load(f)
        
        self.graph = nx.MultiDiGraph()
        for node in nodes_data:
            node_id = node.pop('id')
            self.graph.add_node(node_id, **node)
        for edge in edges_data:
            self.graph.add_edge(edge['source'], edge['target'], **edge)
        
        print(f"✓ Loaded graph: {self.graph.number_of_nodes()} nodes, {self.graph.number_of_edges()} edges")
        
        # Initialize or use existing RAG agent
        if rag_agent:
            self.rag = rag_agent
            print("✓ Using provided RAG agent")
        else:
            print("Initializing RAG agent...")
            self.rag = RAGAgent()
            print("✓ RAG agent initialized")
        
        # Query patterns for routing decisions
        self.query_patterns = {
            'semantic_search': [
                r'what\s+(is|are)',
                r'tell me about',
                r'explain',
                r'describe',
                r'mechanism',
                r'how does',
                r'side effects?',
                r'similar to',
                r'alternative',
            ],
            'structured_query': [
                r'coverage',
                r'insurance',
                r'cost',
                r'price',
                r'cheapest',
                r'expensive',
                r'compare.*price',
                r'jan aushadhi',
                r'nlem',
            ],
            'clinical_decision': [
                r'best.*for',
                r'recommend',
                r'should I (take|prescribe)',
                r'treatment for',
                r'drug.*condition',
                r'evidence',
                r'clinical trial',
                r'guideline',
            ],
            'interaction_check': [
                r'interact',
                r'combination',
                r'together',
                r'safe.*with',
                r'contraindication',
            ]
        }
        
        print("✓ Decider Agent ready")
    
    def analyze_query_intent(self, query: str) -> Dict[str, any]:
        """
        Analyze user query to determine intent and routing strategy
        
        Returns:
            Dictionary with intent classification and confidence
        """
        query_lower = query.lower()
        
        intent_scores = {
            'semantic_search': 0,
            'structured_query': 0,
            'clinical_decision': 0,
            'interaction_check': 0
        }
        
        # Score each intent based on pattern matching
        for intent, patterns in self.query_patterns.items():
            for pattern in patterns:
                if re.search(pattern, query_lower):
                    intent_scores[intent] += 1
        
        # Determine primary intent
        primary_intent = max(intent_scores, key=intent_scores.get)
        confidence = intent_scores[primary_intent] / max(sum(intent_scores.values()), 1)
        
        # Extract entities (drug names, conditions, etc.)
        entities = self._extract_entities(query)
        
        return {
            'primary_intent': primary_intent,
            'confidence': confidence,
            'all_scores': intent_scores,
            'entities': entities,
            'needs_rag': intent_scores['semantic_search'] > 0 or confidence < 0.5,
            'needs_graph': intent_scores['structured_query'] > 0 or intent_scores['clinical_decision'] > 0,
        }
    
    def _extract_entities(self, query: str) -> Dict[str, List[str]]:
        """Extract drug names, conditions, and other entities from query"""
        entities = {
            'drugs': [],
            'conditions': [],
            'insurance_plans': []
        }
        
        # Get all drug names from graph
        drug_names = [self.graph.nodes[n]['properties'].get('name', '').lower() 
                     for n, d in self.graph.nodes(data=True) if d.get('type') == 'Drug']
        
        query_lower = query.lower()
        
        # Find mentioned drugs
        for drug in drug_names:
            if drug and drug in query_lower:
                entities['drugs'].append(drug.title())
        
        # Common conditions
        conditions = ['diabetes', 'hypertension', 'heart disease', 'high blood pressure', 
                     'cholesterol', 'pain', 'infection', 'arthritis']
        for condition in conditions:
            if condition in query_lower:
                entities['conditions'].append(condition)
        
        return entities
    
    def route_query(self, query: str) -> Dict:
        """
        Main routing function - decides how to process query
        
        Args:
            query: User's natural language query
            
        Returns:
            Comprehensive response with data from appropriate sources
        """
        print(f"\n{'='*60}")
        print(f"USER QUERY: {query}")
        print(f"{'='*60}")
        
        # Step 1: Analyze intent
        intent = self.analyze_query_intent(query)
        print(f"\n📊 INTENT ANALYSIS:")
        print(f"   Primary Intent: {intent['primary_intent']}")
        print(f"   Confidence: {intent['confidence']:.2%}")
        print(f"   Needs RAG: {intent['needs_rag']}")
        print(f"   Needs Graph: {intent['needs_graph']}")
        if intent['entities']['drugs']:
            print(f"   Detected Drugs: {', '.join(intent['entities']['drugs'])}")
        if intent['entities']['conditions']:
            print(f"   Detected Conditions: {', '.join(intent['entities']['conditions'])}")
        
        # Step 2: Route to appropriate handler
        if intent['primary_intent'] == 'semantic_search':
            return self._handle_semantic_search(query, intent)
        elif intent['primary_intent'] == 'structured_query':
            return self._handle_structured_query(query, intent)
        elif intent['primary_intent'] == 'clinical_decision':
            return self._handle_clinical_decision(query, intent)
        elif intent['primary_intent'] == 'interaction_check':
            return self._handle_interaction_check(query, intent)
        else:
            # Hybrid approach for unclear intent
            return self._handle_hybrid_query(query, intent)
    
    def _handle_semantic_search(self, query: str, intent: Dict) -> Dict:
        """Handle queries best suited for semantic search"""
        print("\n🔍 ROUTING: Semantic Search (RAG)")
        
        # Search all collections
        rag_results = self.rag.search_all_collections(query, n_results_per_collection=3)
        
        response = {
            'strategy': 'semantic_search',
            'query': query,
            'intent': intent,
            'rag_results': rag_results,
            'graph_results': None
        }
        
        return response
    
    def _handle_structured_query(self, query: str, intent: Dict) -> Dict:
        """Handle queries requiring structured graph queries"""
        print("\n🔗 ROUTING: Structured Graph Query")
        
        graph_results = {}
        
        # Cost/pricing queries
        if 'cost' in query.lower() or 'price' in query.lower() or 'cheapest' in query.lower():
            graph_results['pricing'] = self._get_pricing_comparison()
        
        # Insurance coverage queries
        if 'insurance' in query.lower() or 'coverage' in query.lower():
            if intent['entities']['drugs']:
                graph_results['coverage'] = self._get_insurance_coverage(intent['entities']['drugs'])
            else:
                graph_results['coverage'] = self._get_all_coverage()
        
        # NLEM queries
        if 'nlem' in query.lower() or 'essential' in query.lower():
            graph_results['nlem'] = self._get_nlem_drugs()
        
        response = {
            'strategy': 'structured_query',
            'query': query,
            'intent': intent,
            'rag_results': None,
            'graph_results': graph_results
        }
        
        return response
    
    def _handle_clinical_decision(self, query: str, intent: Dict) -> Dict:
        """Handle clinical decision support queries (hybrid approach)"""
        print("\n🏥 ROUTING: Clinical Decision Support (Hybrid)")
        
        # Use both RAG and graph
        rag_results = self.rag.search_all_collections(query, n_results_per_collection=2)
        
        graph_results = {}
        
        # If specific condition mentioned, find best drugs
        if intent['entities']['conditions']:
            condition = intent['entities']['conditions'][0]
            graph_results['recommendations'] = self._get_best_drugs_for_condition(condition)
        
        # Get evidence (trials + guidelines)
        if intent['entities']['drugs']:
            graph_results['evidence'] = self._get_evidence_for_drugs(intent['entities']['drugs'])
        
        response = {
            'strategy': 'clinical_decision',
            'query': query,
            'intent': intent,
            'rag_results': rag_results,
            'graph_results': graph_results
        }
        
        return response
    
    def _handle_interaction_check(self, query: str, intent: Dict) -> Dict:
        """Handle drug interaction queries"""
        print("\n⚠️  ROUTING: Interaction Check")
        
        graph_results = {}
        
        if len(intent['entities']['drugs']) >= 2:
            # Check for shared targets/pathways
            graph_results['interactions'] = self._check_drug_interactions(intent['entities']['drugs'])
        elif len(intent['entities']['drugs']) == 1:
            # Get all interactions for single drug
            graph_results['drug_profile'] = self._get_drug_interactions(intent['entities']['drugs'][0])
        
        response = {
            'strategy': 'interaction_check',
            'query': query,
            'intent': intent,
            'rag_results': None,
            'graph_results': graph_results
        }
        
        return response
    
    def _handle_hybrid_query(self, query: str, intent: Dict) -> Dict:
        """Handle queries with unclear intent using both RAG and graph"""
        print("\n🔄 ROUTING: Hybrid Approach")
        
        # Use both systems
        rag_results = self.rag.search_all_collections(query, n_results_per_collection=2)
        
        graph_results = {
            'general_info': self._get_general_drug_info(intent['entities']['drugs'])
        }
        
        response = {
            'strategy': 'hybrid',
            'query': query,
            'intent': intent,
            'rag_results': rag_results,
            'graph_results': graph_results
        }
        
        return response
    
    # Graph query helper methods
    
    def _get_pricing_comparison(self) -> List[Dict]:
        """Get pricing comparison for drugs with Jan Aushadhi"""
        results = []
        for node, data in self.graph.nodes(data=True):
            if data.get('type') == 'Drug':
                props = data['properties']
                if props.get('pricing') and props['pricing'].get('jan_aushadhi'):
                    results.append({
                        'drug': props['name'],
                        'mrp': props['pricing'].get('mrp'),
                        'jan_aushadhi': props['pricing']['jan_aushadhi'],
                        'savings_percent': round((1 - props['pricing']['jan_aushadhi'] / props['pricing'].get('mrp', 1)) * 100, 1) if props['pricing'].get('mrp') else 0
                    })
        return sorted(results, key=lambda x: x['savings_percent'], reverse=True)
    
    def _get_insurance_coverage(self, drugs: List[str]) -> Dict:
        """Get insurance coverage for specific drugs"""
        coverage = {}
        for drug_name in drugs:
            drug_node = None
            for node, data in self.graph.nodes(data=True):
                if data.get('type') == 'Drug' and data['properties'].get('name', '').lower() == drug_name.lower():
                    drug_node = node
                    break
            
            if drug_node:
                plans = []
                for edge in self.graph.out_edges(drug_node, data=True):
                    if edge[2].get('type') == 'COVERS':
                        plan_data = self.graph.nodes[edge[1]]
                        plans.append(plan_data['properties'].get('name'))
                coverage[drug_name] = plans
        
        return coverage
    
    def _get_all_coverage(self) -> Dict:
        """Get all insurance plans and their coverage"""
        plans = {}
        for node, data in self.graph.nodes(data=True):
            if data.get('type') == 'InsurancePlan':
                plan_name = data['properties']['name']
                covered_drugs = []
                for edge in self.graph.in_edges(node, data=True):
                    if edge[2].get('type') == 'COVERS':
                        drug_data = self.graph.nodes[edge[0]]
                        covered_drugs.append(drug_data['properties'].get('name'))
                plans[plan_name] = covered_drugs
        return plans
    
    def _get_nlem_drugs(self) -> List[Dict]:
        """Get all NLEM drugs"""
        nlem_drugs = []
        for node, data in self.graph.nodes(data=True):
            if data.get('type') == 'Drug' and data['properties'].get('nlem_listed'):
                nlem_drugs.append({
                    'name': data['properties']['name'],
                    'class': data['properties'].get('therapeutic_class'),
                    'pricing': data['properties'].get('pricing')
                })
        return nlem_drugs
    
    def _get_best_drugs_for_condition(self, condition: str) -> List[Dict]:
        """Find best drugs for a condition based on evidence"""
        # Map conditions to therapeutic classes
        condition_map = {
            'diabetes': 'Antidiabetic',
            'hypertension': 'Antihypertensive',
            'high blood pressure': 'Antihypertensive',
            'cholesterol': 'Antihyperlipidemic',
            'heart disease': 'Antihypertensive',
            'pain': 'Analgesic',
        }
        
        target_class = condition_map.get(condition.lower())
        if not target_class:
            return []
        
        candidates = []
        for node, data in self.graph.nodes(data=True):
            if data.get('type') == 'Drug' and data['properties'].get('therapeutic_class') == target_class:
                # Count evidence
                trials = sum(1 for e in self.graph.out_edges(node, data=True) if e[2].get('type') == 'TESTED_IN')
                guidelines = sum(1 for e in self.graph.in_edges(node, data=True) if e[2].get('type') == 'RECOMMENDS')
                
                candidates.append({
                    'drug': data['properties']['name'],
                    'evidence_score': trials + guidelines,
                    'trials': trials,
                    'guidelines': guidelines,
                    'pricing': data['properties'].get('pricing')
                })
        
        return sorted(candidates, key=lambda x: x['evidence_score'], reverse=True)[:5]
    
    def _get_evidence_for_drugs(self, drugs: List[str]) -> Dict:
        """Get clinical evidence for specific drugs"""
        evidence = {}
        for drug_name in drugs:
            drug_node = None
            for node, data in self.graph.nodes(data=True):
                if data.get('type') == 'Drug' and data['properties'].get('name', '').lower() == drug_name.lower():
                    drug_node = node
                    break
            
            if drug_node:
                trials = []
                guidelines = []
                
                for edge in self.graph.out_edges(drug_node, data=True):
                    if edge[2].get('type') == 'TESTED_IN':
                        trial_data = self.graph.nodes[edge[1]]
                        trials.append(trial_data['properties'].get('title'))
                
                for edge in self.graph.in_edges(drug_node, data=True):
                    if edge[2].get('type') == 'RECOMMENDS':
                        guideline_data = self.graph.nodes[edge[0]]
                        guidelines.append(guideline_data['properties'].get('title'))
                
                evidence[drug_name] = {
                    'trials': trials,
                    'guidelines': guidelines
                }
        
        return evidence
    
    def _check_drug_interactions(self, drugs: List[str]) -> List[Dict]:
        """Check for potential interactions between drugs"""
        interactions = []
        
        # Find drugs in graph
        drug_nodes = []
        for drug_name in drugs:
            for node, data in self.graph.nodes(data=True):
                if data.get('type') == 'Drug' and data['properties'].get('name', '').lower() == drug_name.lower():
                    drug_nodes.append((node, drug_name))
                    break
        
        if len(drug_nodes) >= 2:
            # Check for shared targets
            for i, (node1, name1) in enumerate(drug_nodes):
                targets1 = set()
                pathways1 = set()
                
                for edge in self.graph.out_edges(node1, data=True):
                    if edge[2].get('type') == 'TARGETS':
                        targets1.add(edge[1])
                    elif edge[2].get('type') == 'AFFECTS_PATHWAY':
                        pathways1.add(edge[1])
                
                for node2, name2 in drug_nodes[i+1:]:
                    targets2 = set()
                    pathways2 = set()
                    
                    for edge in self.graph.out_edges(node2, data=True):
                        if edge[2].get('type') == 'TARGETS':
                            targets2.add(edge[1])
                        elif edge[2].get('type') == 'AFFECTS_PATHWAY':
                            pathways2.add(edge[1])
                    
                    shared_targets = targets1 & targets2
                    shared_pathways = pathways1 & pathways2
                    
                    if shared_targets or shared_pathways:
                        interaction = {
                            'drugs': [name1, name2],
                            'shared_targets': [self.graph.nodes[t]['properties'].get('name') for t in shared_targets],
                            'shared_pathways': [self.graph.nodes[p]['properties'].get('name') for p in shared_pathways],
                            'warning': 'Potential interaction - monitor for additive or antagonistic effects'
                        }
                        interactions.append(interaction)
        
        return interactions
    
    def _get_drug_interactions(self, drug_name: str) -> Dict:
        """Get interaction profile for a single drug"""
        drug_node = None
        for node, data in self.graph.nodes(data=True):
            if data.get('type') == 'Drug' and data['properties'].get('name', '').lower() == drug_name.lower():
                drug_node = node
                break
        
        if not drug_node:
            return {}
        
        targets = []
        pathways = []
        
        for edge in self.graph.out_edges(drug_node, data=True):
            if edge[2].get('type') == 'TARGETS':
                target_data = self.graph.nodes[edge[1]]
                targets.append(target_data['properties'].get('name'))
            elif edge[2].get('type') == 'AFFECTS_PATHWAY':
                pathway_data = self.graph.nodes[edge[1]]
                pathways.append(pathway_data['properties'].get('name'))
        
        return {
            'drug': drug_name,
            'targets': targets,
            'pathways': pathways
        }
    
    def _get_general_drug_info(self, drugs: List[str]) -> List[Dict]:
        """Get general information about drugs"""
        info = []
        for drug_name in drugs:
            for node, data in self.graph.nodes(data=True):
                if data.get('type') == 'Drug' and data['properties'].get('name', '').lower() == drug_name.lower():
                    info.append(data['properties'])
                    break
        return info
    
    def format_response(self, response_data: Dict) -> str:
        """
        Format response data into human-readable text
        
        Args:
            response_data: Response dictionary from route_query
            
        Returns:
            Formatted text response
        """
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"RESPONSE TO: {response_data['query']}")
        lines.append(f"Strategy: {response_data['strategy'].upper()}")
        lines.append(f"{'='*60}\n")
        
        # Format RAG results
        if response_data.get('rag_results'):
            lines.append("📚 SEMANTIC SEARCH RESULTS:")
            for collection, results in response_data['rag_results'].items():
                lines.append(f"\n  {collection.upper()}:")
                for i, result in enumerate(results, 1):
                    name = result['metadata'].get('name') or result['metadata'].get('title', 'Unknown')
                    lines.append(f"    {i}. {name} (relevance: {1-result['distance']:.2%})")
                    lines.append(f"       {result['document'][:200]}...")
        
        # Format graph results
        if response_data.get('graph_results'):
            lines.append("\n🔗 KNOWLEDGE GRAPH RESULTS:")
            
            for key, data in response_data['graph_results'].items():
                lines.append(f"\n  {key.upper().replace('_', ' ')}:")
                
                if isinstance(data, list):
                    for item in data[:5]:  # Limit to 5 items
                        if isinstance(item, dict):
                            lines.append(f"    - {json.dumps(item, indent=6)}")
                        else:
                            lines.append(f"    - {item}")
                elif isinstance(data, dict):
                    for k, v in data.items():
                        lines.append(f"    {k}: {v}")
        
        return "\n".join(lines)


if __name__ == "__main__":
    # Initialize decider agent
    decider = DeciderAgent(
        kg_nodes_path="data/knowledge_graph_nodes.json",
        kg_edges_path="data/knowledge_graph_edges.json"
    )
    
    # Test queries
    test_queries = [
        "What is Metformin and how does it work?",  # Semantic search
        "What's the cheapest diabetes medication?",  # Structured query
        "What's the best treatment for high blood pressure?",  # Clinical decision
        "Can I take Ibuprofen and Diclofenac together?",  # Interaction check
        "Tell me about ICMR guidelines for diabetes",  # Hybrid
    ]
    
    print("\n" + "="*60)
    print("DECIDER AGENT - TESTING QUERY ROUTING")
    print("="*60)
    
    for query in test_queries:
        response = decider.route_query(query)
        formatted = decider.format_response(response)
        print(formatted)
        print("\n" + "-"*60 + "\n")
