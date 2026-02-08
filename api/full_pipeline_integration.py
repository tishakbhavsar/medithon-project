"""
Full MediThon Pipeline Integration for API (v2 - Graceful Fallback)
Combines: Gemini Decider Agent + RAG + Graph DB + Insurance DB
Gracefully handles missing dependencies
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, Optional, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

print("\n" + "="*70)
print("[PIPELINE INIT] Starting MediThon Full Pipeline Initialization")
print("="*70)

# ============================================================================
# 1. INITIALIZE GRAPH DATABASE (NetworkX backend for now)
# ============================================================================
graph_db = None
try:
    print("[1/4] Initializing Graph Database...")
    from phase3_knowledge_graph.graph_database import KnowledgeGraph, GraphNode, NodeType, EdgeType
    
    # Initialize with NetworkX backend
    graph_db = KnowledgeGraph(backend="networkx")
    
    # Load and populate knowledge graph
    kg_nodes_path = ROOT / "data" / "knowledge_graph_nodes.json"
    kg_edges_path = ROOT / "data" / "knowledge_graph_edges.json"
    
    if kg_nodes_path.exists() and kg_edges_path.exists():
        with open(kg_nodes_path) as f:
            kg_nodes = json.load(f)
        with open(kg_edges_path) as f:
            kg_edges = json.load(f)
        
        print(f"      Loading {len(kg_nodes)} nodes and {len(kg_edges)} edges...")
        
        # Add nodes using proper API
        for node_data in kg_nodes:
            node = GraphNode(
                node_id=node_data.get('id'),
                node_type=NodeType[node_data.get('node_type', 'DRUG').upper()] if node_data.get('node_type', 'DRUG').upper() in NodeType.__members__ else NodeType.DRUG,
                properties=node_data
            )
            graph_db.add_node(node)
        
        # Add edges using proper API
        for edge_data in kg_edges:
            edge_type = edge_data.get('type', 'HAS_MOA').upper()
            if edge_type not in EdgeType.__members__:
                edge_type = 'HAS_MOA'
            
            graph_db.add_edge(
                edge_data.get('source'),
                edge_data.get('target'),
                EdgeType[edge_type],
                edge_data
            )
        
        print(f"      ✓ Graph DB loaded: {len(kg_nodes)} nodes, {len(kg_edges)} edges")
    else:
        print(f"      ⚠ KG data not found, proceeding without...")
        
except Exception as e:
    print(f"      ⚠ Graph DB init failed: {e}")
    graph_db = None

# ============================================================================
# 2. INITIALIZE RAG AGENT (ChromaDB for embeddings)
# ============================================================================
rag = None
try:
    print("[2/4] Initializing RAG (Vector Database)...")
    from agents.rag_agent import RAGAgent
    
    rag = RAGAgent(persist_directory=str(ROOT / "data" / "vector_db"))
    
    # Build RAG from KG if needed
    kg_nodes_path = ROOT / "data" / "knowledge_graph_nodes.json"
    kg_edges_path = ROOT / "data" / "knowledge_graph_edges.json"
    
    if kg_nodes_path.exists() and kg_edges_path.exists():
        drugs_count = rag.collections['drugs'].count() if rag.collections.get('drugs') else 0
        
        if drugs_count == 0:
            print(f"      Building vector embeddings from KG...")
            rag.build_vector_database_from_kg(str(kg_nodes_path), str(kg_edges_path))
            print(f"      ✓ RAG initialized with embeddings")
        else:
            print(f"      ✓ RAG ready ({drugs_count} drugs indexed)")
            
except ModuleNotFoundError as e:
    print(f"      ⚠ ChromaDB not installed: {e}")
    rag = None
except Exception as e:
    print(f"      ⚠ RAG init failed: {e}")
    rag = None

# ============================================================================
# 3. INITIALIZE INSURANCE DATABASE (SQLite)
# ============================================================================
insurance_db = None
try:
    print("[3/4] Initializing Insurance Database...")
    import importlib.util
    
    db_path = ROOT / "phase6_admin_financial" / "database" / "insurance_database.py"
    spec = importlib.util.spec_from_file_location("insurance_database", str(db_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    InsuranceDatabase = getattr(mod, "InsuranceDatabase")
    
    insurance_db = InsuranceDatabase(str(ROOT / "data" / "insurance_data.db"))
    print(f"      ✓ Insurance DB ready")
    
except Exception as e:
    print(f"      ⚠ Insurance DB init failed: {e}")
    insurance_db = None

# ============================================================================
# 4. INITIALIZE GEMINI DECIDER AGENT (if possible)
# ============================================================================
agent = None
try:
    print("[4/4] Initializing Gemini Decider Agent...")
    
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print(f"      ⚠ GEMINI_API_KEY not set - use: export GEMINI_API_KEY='your_key'")
        agent = None
    else:
        # Fix paths and imports for agent initialization
        sys.path.insert(0, str(ROOT / "agents"))
        
        # Import with proper path setup
        import importlib.util
        
        # Load rag_agent module
        rag_spec = importlib.util.spec_from_file_location(
            "rag_agent", 
            str(ROOT / "agents" / "rag_agent.py")
        )
        rag_module = importlib.util.module_from_spec(rag_spec)
        rag_spec.loader.exec_module(rag_module)
        RAGAgent = rag_module.RAGAgent
        
        # Load gemini_decider_agent with fixed imports
        agent_code = open(ROOT / "agents" / "gemini_decider_agent.py").read()
        
        # Replace problematic imports in the agent code
        agent_code = agent_code.replace(
            "from rag_agent import RAGAgent",
            "# RAGAgent imported via initialization"
        )
        agent_code = agent_code.replace(
            "from phase3_knowledge_graph.graph_database import GraphDatabase",
            "from phase3_knowledge_graph.graph_database import KnowledgeGraph as GraphDatabase"
        )
        
        # Execute the modified agent code
        exec_globals = {
            'genai': __import__('google.generativeai'),
            'Dict': Dict,
            'List': List,
            'Optional': Optional,
            'Tuple': Tuple,
            'json': json,
            'RAGAgent': RAGAgent,
            'sys': sys,
            'os': os,
        }
        
        exec(agent_code, exec_globals)
        GeminiDeciderAgent = exec_globals['GeminiDeciderAgent']
        
        agent = GeminiDeciderAgent(api_key=api_key)
        print(f"      ✓ Gemini Agent ready (Gemini 1.5 Flash)")
        
except Exception as e:
    print(f"      ⚠ Gemini Agent init failed: {e}")
    import traceback
    traceback.print_exc()
    agent = None

print("\n" + "="*70)
print("[PIPELINE INIT] Initialization Complete")
print(f"  Graph DB: {'✓' if graph_db else '✗'}")
print(f"  RAG:      {'✓' if rag else '✗'}")
print(f"  InsDB:    {'✓' if insurance_db else '✗'}")
print(f"  Agent:    {'✓' if agent else '✗'}")
print("="*70 + "\n")

# ============================================================================
# QUERY ROUTING LOGIC
# ============================================================================

def query_graph_db(query_str: str, entities: List[str]) -> Dict[str, Any]:
    """Query the Graph Database for drug/entity information."""
    if not graph_db:
        return {}
    
    try:
        results = {"nodes": []}
        
        # Search by entity names
        for entity in entities:
            for node_id, node in graph_db.nodes.items():
                if entity.lower() in node_id.lower():
                    results["nodes"].append(node.properties)
                    break
        
        return results
    except Exception as e:
        print(f"[GraphDB] Query error: {e}")
        return {}


def query_rag(query_str: str) -> Dict[str, Any]:
    """Query RAG vector database for semantic search."""
    if not rag:
        return {}
    
    try:
        results = {"rag_results": []}
        
        # Search drugs collection
        if rag.collections.get('drugs'):
            rag_results = rag.search_collection('drugs', query_str, top_k=3)
            results["rag_results"].extend(rag_results)
        
        return results
    except Exception as e:
        print(f"[RAG] Query error: {e}")
        return {}


def query_insurance_db(query_str: str, entities: List[str]) -> Dict[str, Any]:
    """Query Insurance Database for coverage information."""
    if not insurance_db:
        return {}
    
    try:
        results = {"coverage": [], "plans": []}
        
        # Get plans
        rows = insurance_db.cursor.execute(
            "SELECT id, insurer_name, plan_name, annual_limit_inr FROM insurance_plans LIMIT 5"
        ).fetchall()
        results["plans"] = [dict(r) for r in rows]
        
        # Get coverage by entity
        for entity in entities:
            rows = insurance_db.cursor.execute(
                "SELECT drug_name, tier, prior_auth FROM formulary_drugs WHERE drug_name LIKE ? LIMIT 3",
                (f"%{entity}%",)
            ).fetchall()
            results["coverage"].extend([dict(r) for r in rows])
        
        return results
    
    except Exception as e:
        print(f"[InsDB] Query error: {e}")
        return {}


def full_pipeline_query(query: str) -> Dict[str, Any]:
    """
    Execute query through full MediThon pipeline:
    1. Intent classification
    2. Multi-source retrieval (Graph DB, RAG, Insurance DB)
    3. LLM synthesis
    """
    
    q = (query or "").strip()
    if not q:
        return {"status": "error", "error": "Query required"}
    
    print(f"\n[QUERY] {q}")
    
    # Try full Gemini Decider Agent first
    if agent:
        try:
            print(f"[QUERY] Using Gemini Decider Agent...")
            
            # 1. Analyze query
            analysis = agent.analyze_query(q)
            intent = analysis.get('intent', 'general')
            print(f"[QUERY] Intent: {intent}")
            
            # 2. Route query
            results = agent.route_query(q, analysis)
            
            # 3. Synthesize
            answer_resp = agent.synthesize_answer(q, analysis, results)
            
            return {
                "status": "success",
                "query": q,
                "intent": intent,
                "answer": answer_resp.get('answer', ''),
                "sources": answer_resp.get('sources', []),
                "mode": "decider_agent",
                "data_retrieved": {
                    "graph_db": len(results.get('graph_results', [])),
                    "rag": len(results.get('rag_results', [])),
                    "insurance_db": len(results.get('insurance_results', []))
                }
            }
        except Exception as e:
            print(f"[QUERY] Agent failed: {e}, falling back...")
    
    # Fallback: Direct multi-source retrieval
    print(f"[QUERY] Using fallback multi-source retrieval...")
    
    q_lower = q.lower()
    
    # Check if medical query
    medical_terms = {'drug', 'medicine', 'coverage', 'insurance', 'health', 'treatment', 'dose', 'cost', 'price', 'pmjay', 'tier'}
    is_medical = any(term in q_lower for term in medical_terms)
    
    if not is_medical:
        return {
            "status": "success",
            "query": q,
            "answer": "I'm a pharmaceutical information assistant. Ask about drugs, coverage, or insurance.",
            "sources": ["System"],
            "mode": "fallback_non_medical"
        }
    
    # Extract entities (simple)
    words = q.split()
    entities = [w for w in words if len(w) > 2 and w[0].isupper()]
    
    if not entities:
        return {
            "status": "success",
            "query": q,
            "answer": "Please specify a drug name or ask about a specific insurance plan.",
            "sources": ["System"],
            "mode": "fallback_no_entities"
        }
    
    # Query all sources
    kb_results = query_graph_db(q, entities)
    rag_results = query_rag(q)
    db_results = query_insurance_db(q, entities)
    
    # Build answer
    answer_lines = []
    sources = []
    
    if kb_results.get("nodes"):
        sources.append("Graph DB")
        for node in kb_results["nodes"][:2]:
            answer_lines.append(f"**{node.get('id')}** ({node.get('node_type')})")
            if node.get('therapeutic_class'):
                answer_lines.append(f"  Class: {node.get('therapeutic_class')}")
            if node.get('mrp_inr'):
                answer_lines.append(f"  MRP: ₹{node.get('mrp_inr')}")
    
    if db_results.get("coverage"):
        sources.append("Insurance DB")
        for coverage in db_results["coverage"][:2]:
            tier = coverage.get('tier', '?')
            prior = 'Yes' if coverage.get('prior_auth') else 'No'
            answer_lines.append(f"**{coverage.get('drug_name')}**: Tier {tier}, Prior Auth: {prior}")
    
    if rag_results.get("rag_results"):
        sources.append("RAG")
        for item in rag_results["rag_results"][:1]:
            if isinstance(item, dict):
                answer_lines.append(f"*{item.get('text', '')[:100]}...*")
    
    answer = "\n".join(answer_lines) if answer_lines else "No information found."
    
    return {
        "status": "success",
        "query": q,
        "answer": answer,
        "sources": sources or ["System"],
        "mode": "fallback_multi_source",
        "data_retrieved": {
            "graph_db": len(kb_results.get("nodes", [])),
            "rag": len(rag_results.get("rag_results", [])),
            "insurance_db": len(db_results.get("coverage", []))
        }
    }
