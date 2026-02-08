"""
Full intelligent query pipeline: Intent Analysis -> Multi-source Retrieval -> LLM Synthesis
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List

ROOT = Path(__file__).resolve().parents[1]


def load_json(relpath: str):
    """Load JSON from data directory."""
    p = ROOT / relpath
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def analyze_query_intent(query: str) -> Dict[str, Any]:
    """Use Gemini to understand query intent and required sources."""
    try:
        import google.generativeai as genai
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            return {"intent": "general", "sources": ["kg", "db"], "confidence": 0.5}
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        prompt = f"""Analyze this medical/pharmaceutical query and classify its intent.

Query: "{query}"

Return ONLY a JSON object (no markdown, no code blocks):
{{
  "intent": one of [drug_info, coverage, pricing, guidelines, mechanism, side_effects, interaction, comparison, general],
  "entities": list of drug/condition names mentioned,
  "sources_needed": list of ["kg", "db", "rag", "all"],
  "confidence": 0.0 to 1.0
}}

Example response:
{{"intent": "coverage", "entities": ["Metformin"], "sources_needed": ["db", "kg"], "confidence": 0.9}}
"""
        
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Clean markdown if present
        if text.startswith('```'):
            text = '\n'.join(text.split('\n')[1:-1])
            if text.startswith('json'):
                text = text[4:]
        
        result = json.loads(text)
        print(f"[Intent Analysis] {result}")
        return result
    except Exception as e:
        print(f"Intent analysis failed: {e}, using fallback")
        return {"intent": "general", "entities": [], "sources_needed": ["kg", "db", "all"], "confidence": 0.3}


def retrieve_from_kg(query: str, entities: List[str]) -> Dict[str, Any]:
    """Retrieve from Knowledge Graph."""
    kg_nodes = load_json("data/knowledge_graph_nodes.json")
    kg_edges = load_json("data/knowledge_graph_edges.json")
    
    results = {"nodes": [], "relationships": []}
    
    # Search by entity names
    for entity in entities:
        for node in kg_nodes:
            if entity.lower() in (node.get('id', '') or '').lower():
                results['nodes'].append(node)
                
                # Find related edges
                related = [e for e in kg_edges if e.get('source') == node.get('id')]
                results['relationships'].extend(related[:5])
    
    # If no exact match, search by therapeutic class or query keywords
    if not results['nodes']:
        q_lower = query.lower()
        for node in kg_nodes:
            if node.get('node_type') == 'Drug':
                if q_lower in (node.get('id', '') or '').lower() or q_lower in str(node.get('therapeutic_class', '')).lower():
                    results['nodes'].append(node)
    
    return results


def retrieve_from_db(query: str, entities: List[str], db) -> Dict[str, Any]:
    """Retrieve from Insurance Database."""
    results = {"drugs": [], "plans": [], "coverage": []}
    
    try:
        # Search by entity drug names
        for entity in entities:
            rows = db.cursor.execute(
                "SELECT DISTINCT drug_name, category FROM formulary_drugs WHERE drug_name LIKE ? LIMIT 5",
                (f"%{entity}%",)
            ).fetchall()
            results['drugs'].extend([dict(r) for r in rows])
        
        # Get all plans
        rows = db.cursor.execute("SELECT id, insurer_name, plan_name, annual_limit_inr FROM insurance_plans LIMIT 10").fetchall()
        results['plans'] = [dict(r) for r in rows]
        
        # Get coverage info for entities
        for entity in entities:
            rows = db.cursor.execute(
                "SELECT plan_id, drug_name, tier, prior_auth FROM formulary_drugs WHERE drug_name LIKE ? LIMIT 5",
                (f"%{entity}%",)
            ).fetchall()
            results['coverage'].extend([dict(r) for r in rows])
    except Exception as e:
        print(f"DB retrieval error: {e}")
    
    return results


def synthesize_answer(query: str, kg_data: Dict, db_data: Dict, intent: str) -> str:
    """Use Gemini to synthesize a coherent answer from retrieved data."""
    try:
        import google.generativeai as genai
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            return "Data retrieved but LLM synthesis unavailable. " + json.dumps({"kg": kg_data, "db": db_data})
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Build context from retrieved data
        kg_context = ""
        if kg_data['nodes']:
            kg_context = f"Knowledge Graph Info: {json.dumps([{k: v for k, v in n.items() if k in ['id', 'node_type', 'therapeutic_class', 'mrp_inr']} for n in kg_data['nodes'][:3]])}"
        
        db_context = ""
        if db_data['coverage']:
            db_context = f"Insurance Coverage: {json.dumps([{k: v for k, v in c.items() if k in ['drug_name', 'tier', 'prior_auth']} for c in db_data['coverage'][:3]])}"
        if db_data['plans']:
            db_context += f"\nAvailable Plans: {json.dumps([{k: v for k, v in p.items() if k in ['insurer_name', 'plan_name', 'annual_limit_inr']} for p in db_data['plans'][:2]])}"
        
        prompt = f"""You are a pharmaceutical information assistant. Answer the user's query using the provided data.

User Query: "{query}"

Query Intent: {intent}

Retrieved Data:
{kg_context}

{db_context}

Provide a clear, concise answer (2-4 sentences) that directly addresses the query using the retrieved information.
If relevant, mention specific drug names, prices, coverage, or guidelines.
Be helpful and evidence-based."""

        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Synthesis failed: {e}")
        # Fallback: return formatted data
        lines = []
        if kg_data['nodes']:
            for n in kg_data['nodes'][:2]:
                lines.append(f"**{n.get('id')}** ({n.get('node_type')}): {n.get('therapeutic_class', 'N/A')}")
                if n.get('mrp_inr'):
                    lines.append(f"  MRP: ₹{n['mrp_inr']}")
        
        if db_data['coverage']:
            for c in db_data['coverage'][:2]:
                lines.append(f"**{c.get('drug_name')}**: Tier {c.get('tier', '?')}, Prior Auth: {'Yes' if c.get('prior_auth') else 'No'}")
        
        return "\n".join(lines) if lines else "No information found for this query."


def full_query_pipeline(query: str, db) -> Dict[str, Any]:
    """
    Complete intelligent query pipeline:
    1. Analyze intent
    2. Retrieve from multiple sources
    3. Synthesize answer using LLM
    """
    q = (query or "").strip()
    if not q:
        return {"error": "Query is required"}
    
    # Step 1: Analyze intent
    analysis = analyze_query_intent(q)
    intent = analysis.get('intent', 'general')
    entities = analysis.get('entities', [])
    sources = analysis.get('sources_needed', ['kg', 'db'])
    
    # Step 2: Multi-source retrieval
    kg_data = retrieve_from_kg(q, entities) if 'kg' in sources or 'all' in sources else {}
    db_data = retrieve_from_db(q, entities, db) if 'db' in sources or 'all' in sources else {}
    
    # Step 3: Synthesize answer using LLM
    answer = synthesize_answer(q, kg_data, db_data, intent)
    
    # Build sources list
    sources_cited = []
    if kg_data['nodes']:
        sources_cited.append("Knowledge Graph")
    if db_data['coverage'] or db_data['plans']:
        sources_cited.append("Insurance Database")
    
    return {
        "status": "success",
        "query": q,
        "intent": intent,
        "answer": answer,
        "sources": sources_cited,
        "mode": "full_pipeline",
        "data_retrieved": {
            "kg_nodes": len(kg_data.get('nodes', [])),
            "db_coverage": len(db_data.get('coverage', [])),
            "db_plans": len(db_data.get('plans', []))
        }
    }
