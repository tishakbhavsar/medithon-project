"""
ROBUST MediThon Query Pipeline - Simple & Working
No RAG complexity, no broken imports, pure functionality
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List

ROOT = Path(__file__).resolve().parents[1]

print("\n[PIPELINE] Initializing...\n")

# ============================================================================
# 1. LOAD DATA (Simple JSON + SQLite)
# ============================================================================

# Load Knowledge Graph
kg_nodes = []
kg_edges = []
try:
    with open(ROOT / "data" / "knowledge_graph_nodes.json") as f:
        kg_nodes = json.load(f)
    with open(ROOT / "data" / "knowledge_graph_edges.json") as f:
        kg_edges = json.load(f)
    print(f"✓ Knowledge Graph: {len(kg_nodes)} nodes, {len(kg_edges)} edges")
except Exception as e:
    print(f"✗ KG load failed: {e}")

# Load Insurance DB
insurance_db = None
try:
    import importlib.util
    db_path = ROOT / "phase6_admin_financial" / "database" / "insurance_database.py"
    spec = importlib.util.spec_from_file_location("insurance_database", str(db_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    InsuranceDatabase = getattr(mod, "InsuranceDatabase")
    insurance_db = InsuranceDatabase(str(ROOT / "data" / "insurance_data.db"))
    print(f"✓ Insurance DB: Ready")
except Exception as e:
    print(f"✗ Insurance DB failed: {e}")

# ============================================================================
# 2. GEMINI LLM (Direct API - No agent complexity)
# ============================================================================

gemini_available = False
try:
    import google.generativeai as genai
    api_key = os.getenv('GEMINI_API_KEY')
    if api_key:
        genai.configure(api_key=api_key)
        print(f"✓ Gemini LLM: Ready")
        gemini_available = True
    else:
        print(f"⚠ Gemini: No API key (set GEMINI_API_KEY)")
except Exception as e:
    print(f"⚠ Gemini: {e}")

print("\n" + "="*70 + "\n")

# ============================================================================
# 3. QUERY PIPELINE
# ============================================================================

def search_kg(entities: List[str]) -> List[Dict]:
    """Search Knowledge Graph for entities."""
    results = []
    for entity in entities:
        entity_lower = entity.lower()
        for node in kg_nodes:
            if entity_lower == node.get('id', '').lower() or entity_lower in node.get('id', '').lower():
                results.append(node)
                break
    return results


def search_insurance_db(entities: List[str]) -> List[Dict]:
    """Search Insurance Database for drug coverage."""
    if not insurance_db:
        return []
    
    results = []
    try:
        for entity in entities:
            rows = insurance_db.cursor.execute(
                "SELECT drug_name, tier, prior_auth FROM formulary_drugs WHERE drug_name LIKE ? LIMIT 3",
                (f"%{entity}%",)
            ).fetchall()
            results.extend([dict(r) for r in rows])
    except:
        pass
    
    return results


def synthesize_with_gemini(query: str, kg_data: List[Dict], db_data: List[Dict]) -> str:
    """Use Gemini to synthesize answer from retrieved data."""
    if not gemini_available:
        return format_answer_simple(kg_data, db_data)
    
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        context = "KNOWLEDGE GRAPH DATA:\n"
        for item in kg_data[:3]:
            context += f"- {item.get('id')} ({item.get('node_type')}): {item.get('therapeutic_class', 'N/A')}\n"
            if item.get('mrp_inr'):
                context += f"  Price: ₹{item.get('mrp_inr')}\n"
        
        context += "\nINSURANCE COVERAGE DATA:\n"
        for item in db_data[:3]:
            tier = item.get('tier', '?')
            prior = 'Yes' if item.get('prior_auth') else 'No'
            context += f"- {item.get('drug_name')}: Tier {tier}, Prior Auth: {prior}\n"
        
        prompt = f"""Answer this pharmaceutical question concisely (2-3 sentences):

Query: {query}

Available Data:
{context}

Answer based on the data above. Be specific with drug names, prices, and coverage."""
        
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[Synthesis Error] {e}")
        return format_answer_simple(kg_data, db_data)


def format_answer_simple(kg_data: List[Dict], db_data: List[Dict]) -> str:
    """Format answer without Gemini."""
    lines = []
    
    for item in kg_data[:2]:
        lines.append(f"**{item.get('id')}** ({item.get('node_type')})")
        if item.get('therapeutic_class'):
            lines.append(f"  Class: {item.get('therapeutic_class')}")
        if item.get('mrp_inr'):
            lines.append(f"  MRP: ₹{item.get('mrp_inr')}")
    
    for item in db_data[:2]:
        tier = item.get('tier', '?')
        prior = 'Yes' if item.get('prior_auth') else 'No'
        lines.append(f"**{item.get('drug_name')}**: Tier {tier}, Prior Auth: {prior}")
    
    return "\n".join(lines) if lines else "No information found."


def process_query(query: str) -> Dict[str, Any]:
    """Main query pipeline."""
    q = (query or "").strip()
    if not q:
        return {"status": "error", "error": "Query required"}
    
    # Detect medical query
    medical_keywords = {'drug', 'medicine', 'coverage', 'insurance', 'cost', 'price', 'tier', 'pmjay', 'formulary', 'pharmacy', 'health', 'treatment', 'dose'}
    is_medical = any(kw in q.lower() for kw in medical_keywords)
    
    if not is_medical:
        return {
            "status": "success",
            "query": q,
            "answer": "I'm a pharmaceutical assistant. Ask about drugs, coverage, pricing, or insurance.",
            "sources": ["System"],
            "mode": "non_medical"
        }
    
    # Extract entities (capitalized words, likely drug names)
    words = q.split()
    entities = [w for w in words if len(w) > 2 and w[0].isupper()]
    
    if not entities:
        return {
            "status": "success",
            "query": q,
            "answer": "Please specify a drug name (e.g., 'Metformin', 'Insulin').",
            "sources": ["System"],
            "mode": "no_entities"
        }
    
    # Search all sources
    kg_results = search_kg(entities)
    db_results = search_insurance_db(entities)
    
    # Synthesize answer
    if kg_results or db_results:
        answer = synthesize_with_gemini(q, kg_results, db_results)
        sources = []
        if kg_results:
            sources.append("Knowledge Graph")
        if db_results:
            sources.append("Insurance DB")
        
        return {
            "status": "success",
            "query": q,
            "answer": answer,
            "sources": sources,
            "mode": "full_pipeline",
            "data": {
                "kg_nodes": len(kg_results),
                "db_records": len(db_results)
            }
        }
    else:
        return {
            "status": "success",
            "query": q,
            "answer": f"No data found for {', '.join(entities)}. Check spelling.",
            "sources": ["System"],
            "mode": "no_data"
        }
