"""
Full MediThon Pipeline Integration (v3 - Clean & Robust)
Combines: Gemini Decider Agent + RAG + Graph DB + Insurance DB
With graceful error handling and fallbacks
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, Any, Optional, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

print("\n" + "="*80)
print("[PIPELINE] Initializing Full MediThon Pipeline")
print("="*80)

# ============================================================================
# 1. GRAPH DATABASE (KnowledgeGraph with NetworkX)
# ============================================================================
graph_db = None
try:
    print("[1/4] Graph Database...")
    from phase3_knowledge_graph.graph_database import KnowledgeGraph, GraphNode, NodeType, EdgeType
    
    graph_db = KnowledgeGraph(backend="networkx")
    
    kg_nodes_path = ROOT / "data" / "knowledge_graph_nodes.json"
    kg_edges_path = ROOT / "data" / "knowledge_graph_edges.json"
    
    if kg_nodes_path.exists() and kg_edges_path.exists():
        with open(kg_nodes_path) as f:
            kg_nodes = json.load(f)
        with open(kg_edges_path) as f:
            kg_edges = json.load(f)
        
        # Populate graph
        for node_data in kg_nodes:
            try:
                node_type = NodeType[node_data.get('node_type', 'DRUG').upper()]
            except:
                node_type = NodeType.DRUG
            
            node = GraphNode(
                node_id=node_data.get('id'),
                node_type=node_type,
                properties=node_data
            )
            graph_db.add_node(node)
        
        for edge_data in kg_edges:
            try:
                graph_db.add_edge(
                    edge_data.get('source'),
                    edge_data.get('target'),
                    EdgeType.HAS_MOA,
                    edge_data
                )
            except:
                pass
        
        print(f"      ✓ Loaded {len(kg_nodes)} nodes, {len(kg_edges)} edges")
    else:
        print(f"      ⚠ KG data files not found")
        
except Exception as e:
    print(f"      ⚠ Graph DB init failed: {e}")
    graph_db = None

# ============================================================================
# 2. RAG (ChromaDB with Sentence Transformers)
# ============================================================================
rag = None
try:
    print("[2/4] RAG Vector Database...")
    from agents.rag_agent import RAGAgent
    
    rag = RAGAgent(persist_directory=str(ROOT / "data" / "vector_db"))
    
    kg_nodes_path = ROOT / "data" / "knowledge_graph_nodes.json"
    kg_edges_path = ROOT / "data" / "knowledge_graph_edges.json"
    
    if kg_nodes_path.exists() and kg_edges_path.exists():
        drugs_count = rag.collections['drugs'].count() if rag.collections.get('drugs') else 0
        
        if drugs_count == 0:
            print(f"      Building embeddings (one-time)...")
            rag.build_vector_database_from_kg(str(kg_nodes_path), str(kg_edges_path))
        
        drugs_count = rag.collections['drugs'].count()
        print(f"      ✓ RAG ready with {drugs_count} indexed drugs")
            
except ModuleNotFoundError as e:
    print(f"      ⚠ Missing dependency: {e}")
    rag = None
except Exception as e:
    print(f"      ⚠ RAG init failed: {e}")
    rag = None

# ============================================================================
# 3. INSURANCE DATABASE (SQLite)
# ============================================================================
insurance_db = None
try:
    print("[3/4] Insurance Database...")
    import importlib.util
    
    db_path = ROOT / "phase6_admin_financial" / "database" / "insurance_database.py"
    spec = importlib.util.spec_from_file_location("insurance_database", str(db_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    InsuranceDatabase = getattr(mod, "InsuranceDatabase")
    
    insurance_db = InsuranceDatabase(str(ROOT / "data" / "insurance_data.db"))
    print(f"      ✓ Insurance DB ready")
    
except Exception as e:
    print(f"      ⚠ Insurance DB failed: {e}")
    insurance_db = None

# ============================================================================
# 4. GEMINI DECIDER AGENT (with graceful fallback)
# ============================================================================
agent = None
try:
    print("[4/4] Gemini Decider Agent...")
    
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print(f"      ⚠ Set API key: export GEMINI_API_KEY='your_key_here'")
        agent = None
    else:
        # Try to import and initialize agent
        sys.path.insert(0, str(ROOT / "agents"))
        
        # Import with proper module loading
        import importlib.util
        
        spec = importlib.util.spec_from_file_location(
            "gemini_decider_agent_module",
            str(ROOT / "agents" / "gemini_decider_agent.py")
        )
        module = importlib.util.module_from_spec(spec)
        
        # Inject dependencies
        module.sys = sys
        module.os = os
        module.RAGAgent = RAGAgent if rag else None
        
        # Manually set GraphDatabase to KnowledgeGraph
        from phase3_knowledge_graph.graph_database import KnowledgeGraph
        module.GraphDatabase = KnowledgeGraph
        
        try:
            spec.loader.exec_module(module)
            GeminiDeciderAgent = module.GeminiDeciderAgent
            agent = GeminiDeciderAgent(api_key=api_key)
            print(f"      ✓ Gemini Agent ready")
        except Exception as agent_err:
            print(f"      ⚠ Agent init error: {agent_err}")
            agent = None
        
except Exception as e:
    print(f"      ⚠ Gemini Agent setup failed: {e}")
    agent = None

print("\n" + "="*80)
print("[PIPELINE] Status:")
print(f"  Graph DB:     {'✓ Active' if graph_db else '✗ Offline'}")
print(f"  RAG:          {'✓ Active' if rag else '✗ Offline'}")
print(f"  Insurance DB: {'✓ Active' if insurance_db else '✗ Offline'}")
print(f"  Gemini Agent: {'✓ Active' if agent else '✗ Offline (set GEMINI_API_KEY)'}")
print("="*80 + "\n")

# ============================================================================
# INTELLIGENT QUERY PIPELINE
# ============================================================================

def full_pipeline_query(query: str) -> Dict[str, Any]:
    """
    Execute query through full MediThon pipeline:
    1. Intent analysis (Gemini)
    2. Multi-source retrieval (Graph DB, RAG, Insurance DB)
    3. Answer synthesis (Gemini)
    """
    
    q = (query or "").strip()
    if not q:
        return {"status": "error", "error": "Query required"}
    
    print(f"\n[QUERY] Processing: '{q}'")
    
    # ===== TRY GEMINI DECIDER AGENT FIRST =====
    if agent:
        try:
            print(f"[QUERY] Using Gemini Decider Agent + Multi-source Retrieval")
            
            # 1. Analyze query
            analysis = agent.analyze_query(q)
            intent = analysis.get('intent', 'general')
            confidence = analysis.get('confidence', 0.5)
            print(f"[QUERY] Intent: {intent} (confidence: {confidence})")
            
            # 2. Route to sources
            results = agent.route_query(q, analysis)
            print(f"[QUERY] Retrieved: {len(results.get('graph_results', []))} graph, {len(results.get('rag_results', []))} rag, {len(results.get('insurance_results', []))} insurance")
            
            # 3. Synthesize answer
            answer_resp = agent.synthesize_answer(q, analysis, results)
            
            return {
                "status": "success",
                "query": q,
                "intent": intent,
                "answer": answer_resp.get('answer', ''),
                "reasoning": answer_resp.get('reasoning'),
                "sources": answer_resp.get('sources', []),
                "mode": "gemini_decider_agent",
                "data_retrieved": {
                    "graph_db": len(results.get('graph_results', [])),
                    "rag": len(results.get('rag_results', [])),
                    "insurance_db": len(results.get('insurance_results', []))
                }
            }
        except Exception as e:
            print(f"[QUERY] Gemini Agent error: {e}, falling back to multi-source...")
    
    # ===== FALLBACK: DIRECT MULTI-SOURCE RETRIEVAL =====
    print(f"[QUERY] Using Fallback Multi-source Retrieval")
    
    q_lower = q.lower()
    
    # Check if medical query
    medical_markers = {
        'drug', 'medicine', 'coverage', 'insurance', 'health', 'treatment',
        'dose', 'cost', 'price', 'pmjay', 'tier', 'formulary', 'pharmacy',
        'medication', 'reimbursement', 'plan', 'covered'
    }
    is_medical = any(marker in q_lower for marker in medical_markers)
    
    if not is_medical:
        return {
            "status": "success",
            "query": q,
            "answer": "I'm specialized in pharmaceutical information. Ask me about drugs, coverage, pricing, or insurance.",
            "sources": ["System"],
            "mode": "clarification_non_medical"
        }
    
    # Extract entities
    words = q.split()
    entities = [w for w in words if len(w) > 2 and w[0].isupper()]
    
    results = {"graph": [], "rag": [], "insurance": []}
    
    #Query Graph DB
    if graph_db and entities:
        try:
            for entity in entities:
                for node_id, node in graph_db.nodes.items():
                    if entity.lower() in node_id.lower():
                        results["graph"].append(node.properties)
        except:
            pass
    
    # Query RAG
    if rag:
        try:
            rag_hits = rag.search_collection('drugs', q, top_k=2)
            results["rag"].extend(rag_hits)
        except:
            pass
    
    # Query Insurance DB
    if insurance_db and entities:
        try:
            for entity in entities:
                rows = insurance_db.cursor.execute(
                    "SELECT drug_name, tier, prior_auth FROM formulary_drugs WHERE drug_name LIKE ? LIMIT 3",
                    (f"%{entity}%",)
                ).fetchall()
                results["insurance"].extend([dict(r) for r in rows])
        except:
            pass
    
    # Build answer
    answer_lines = []
    sources = []
    
    if results["graph"]:
        sources.append("Graph DB")
        for item in results["graph"][:2]:
            answer_lines.append(f"**{item.get('id')}** ({item.get('node_type')})")
            if item.get('therapeutic_class'):
                answer_lines.append(f"  Class: {item.get('therapeutic_class')}")
            if item.get('mrp_inr'):
                answer_lines.append(f"  Price: ₹{item.get('mrp_inr')}")
    
    if results["insurance"]:
        sources.append("Insurance DB")
        for item in results["insurance"][:2]:
            tier = item.get('tier', '?')
            prior = 'Required' if item.get('prior_auth') else 'Not required'
            answer_lines.append(f"**{item.get('drug_name')}**: Tier {tier}, Prior Auth: {prior}")
    
    if results["rag"]:
        sources.append("RAG")
        for item in results["rag"][:1]:
            if isinstance(item, dict) and 'text' in item:
                answer_lines.append(f"*{item['text'][:150]}*")
    
    answer = "\n".join(answer_lines) if answer_lines else "No information found. Check the drug name spelling."
    
    return {
        "status": "success",
        "query": q,
        "answer": answer,
        "sources": sources if sources else ["System"],
        "mode": "multi_source_retrieval",
        "data_retrieved": {
            "graph_db": len(results["graph"]),
            "rag": len(results["rag"]),
            "insurance_db": len(results["insurance"])
        }
    }
