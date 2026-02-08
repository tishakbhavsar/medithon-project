"""
Full intelligent query pipeline V2: Intent Analysis -> Multi-source Retrieval -> LLM Synthesis
Improved version with better entity extraction and fallback logic
"""

import os
import json
import re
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
    """
    Analyze query intent and extract entities.
    Returns low confidence for non-medical queries.
    """
    q_lower = query.lower()
    
    # Check if this is even a medical/pharmaceutical query
    medical_indicators = {
        'coverage', 'insurance', 'drug', 'medicine', 'treatment', 'therapy', 'disease',
        'symptom', 'dosage', 'dose', 'price', 'cost', 'formulary', 'pharmacy', 'doctor',
        'hospital', 'clinic', 'health', 'healthcare', 'condition', 'illness', 'diagnosis',
        'prescription', 'medication', 'pmjay', 'ayushman', 'reimbursement', 'tier',
        'covered', 'cover', 'prior', 'auth'
    }
    
    is_medical = any(indicator in q_lower for indicator in medical_indicators)
    
    # If query has no medical indicators and is very short/generic, mark as non-medical
    if not is_medical and len(q_lower) < 20:
        return {
            "intent": "non_medical",
            "entities": [],
            "sources_needed": [],
            "confidence": 0.0
        }
    
    # Keyword-based intent detection
    keywords = {
        'coverage': ['cover', 'covered', 'coverage', 'reimburse', 'insurance', 'included', 'excluded', 'pmjay', 'ayushman'],
        'pricing': ['price', 'cost', 'expensive', 'afford', 'mrp', 'rupee', 'rs', 'inr'],
        'mechanism': ['mechanism', 'how', 'work', 'effect', 'action', 'receptor'],
        'side_effects': ['side effect', 'adverse', 'reaction', 'symptom', 'allergy', 'toxicity'],
        'interaction': ['interact', 'interaction', 'conflict', 'compatibility', 'together', 'combine'],
        'guidelines': ['guideline', 'recommended', 'dose', 'dosage', 'treatment', 'therapy'],
    }
    
    detected_intent = 'general'
    for intent, kw_list in keywords.items():
        if any(k in q_lower for k in kw_list):
            detected_intent = intent
            break
    
    # Extract entities - first try Gemini, then heuristics
    entities = []
    
    try:
        import google.generativeai as genai
        api_key = os.getenv('GEMINI_API_KEY')
        if api_key:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            prompt = f"""Extract ONLY drug and disease names from this query. Return ONLY valid medical entities.
Return a JSON object with no extra text:
{{"entities": ["name1", "name2"]}}

Query: "{query}"

Only include legitimate drug names or medical conditions. Return empty list if no drugs/diseases found."""
            
            response = model.generate_content(prompt)
            text = response.text.strip()
            
            # Clean markdown
            if text.startswith('```'):
                text = '\n'.join(text.split('\n')[1:-1])
            if text.startswith('json'):
                text = text[4:].lstrip()
            
            parsed = json.loads(text)
            entities = parsed.get('entities', [])
            if entities:
                print(f"[Intent Analysis] Gemini extracted: {entities}")
    except Exception as e:
        print(f"[Intent Analysis] Gemini skipped: {e}")
    
    # Fallback: extract capitalized words (likely drug names)
    if not entities and is_medical:
        words = re.findall(r'\b[A-Z][a-z]+\b', query)
        common_words = {'Is', 'Are', 'The', 'And', 'Or', 'By', 'For', 'What', 'When', 'Can', 'Does', 'How', 'Please', 'Do', 'In', 'Covered', 'PMJAY'}
        entities = [w for w in words if w not in common_words]
    
    result = {
        "intent": detected_intent,
        "entities": entities,
        "sources_needed": ["kg", "db"] if is_medical else [],
        "confidence": 0.7 if (is_medical and (detected_intent != 'general' or entities)) else (0.4 if is_medical else 0.0)
    }
    print(f"[Intent Analysis] Query: '{query}' -> Intent: {detected_intent}, Entities: {entities}, Medical: {is_medical}, Confidence: {result['confidence']}")
    return result


def retrieve_from_kg(query: str, entities: List[str]) -> Dict[str, Any]:
    """Retrieve from Knowledge Graph - only with valid entity matches."""
    kg_nodes = load_json("data/knowledge_graph_nodes.json")
    kg_edges = load_json("data/knowledge_graph_edges.json")
    
    results = {"nodes": [], "relationships": []}
    
    # ONLY search if we have valid entities extracted
    if not entities or all(len(e) <= 2 for e in entities):
        print(f"[KG Retrieval] No valid entities, skipping fuzzy match")
        return results
    
    # Search by entity names only (no fuzzy matching on general queries)
    for entity in entities:
        entity_lower = entity.lower()
        for node in kg_nodes:
            node_id_lower = (node.get('id', '') or '').lower()
            # Exact or starts-with match
            if entity_lower == node_id_lower or node_id_lower.startswith(entity_lower):
                results['nodes'].append(node)
                # Add related edges
                related = [e for e in kg_edges if e.get('source') == node.get('id')]
                results['relationships'].extend(related[:5])
    
    print(f"[KG Retrieval] Found {len(results['nodes'])} nodes from {len(entities)} entities")
    return results


def retrieve_from_db(query: str, entities: List[str], db) -> Dict[str, Any]:
    """Retrieve from Insurance Database."""
    results = {"drugs": [], "plans": [], "coverage": []}
    
    try:
        # Search by entity drug names (exact + LIKE)
        for entity in entities:
            # Try exact match first
            rows = db.cursor.execute(
                "SELECT DISTINCT drug_name, category FROM formulary_drugs WHERE drug_name = ? LIMIT 5",
                (entity,)
            ).fetchall()
            results['drugs'].extend([dict(r) for r in rows])
            
            # Try LIKE match
            if not rows:
                rows = db.cursor.execute(
                    "SELECT DISTINCT drug_name, category FROM formulary_drugs WHERE drug_name LIKE ? LIMIT 5",
                    (f"%{entity}%",)
                ).fetchall()
                results['drugs'].extend([dict(r) for r in rows])
        
        # Get all available plans
        rows = db.cursor.execute(
            "SELECT id, insurer_name, plan_name, annual_limit_inr FROM insurance_plans LIMIT 10"
        ).fetchall()
        results['plans'] = [dict(r) for r in rows]
        
        # Get coverage info for found drugs
        for entity in entities:
            rows = db.cursor.execute(
                "SELECT plan_id, drug_name, tier, prior_auth FROM formulary_drugs WHERE drug_name LIKE ? LIMIT 5",
                (f"%{entity}%",)
            ).fetchall()
            results['coverage'].extend([dict(r) for r in rows])
    except Exception as e:
        print(f"[DB Retrieval] Error: {e}")
    
    print(f"[DB Retrieval] Found {len(results['coverage'])} coverage records")
    return results


def synthesize_answer(query: str, kg_data: Dict, db_data: Dict, intent: str) -> str:
    """Use Gemini to synthesize a coherent answer from retrieved data."""
    try:
        import google.generativeai as genai
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            return format_fallback_answer(kg_data, db_data, intent)
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Build context from retrieved data
        context = ""
        if kg_data['nodes']:
            context += "\n## Knowledge Base Information:\n"
            for n in kg_data['nodes'][:3]:
                context += f"\n- **{n.get('id')}** ({n.get('node_type')})"
                if n.get('therapeutic_class'):
                    context += f"\n  Therapeutic Class: {n.get('therapeutic_class')}"
                if n.get('mrp_inr'):
                    context += f"\n  Price (MRP): ₹{n.get('mrp_inr')}"
                if n.get('mechanism'):
                    context += f"\n  Mechanism: {n.get('mechanism')}"
        
        if db_data['coverage']:
            context += "\n## Insurance Coverage Information:\n"
            for c in db_data['coverage'][:3]:
                tier = c.get('tier', '?')
                prior = 'Yes' if c.get('prior_auth') else 'No'
                context += f"\n- **{c.get('drug_name')}**: Tier {tier}, Prior Authorization: {prior}"
        
        if db_data['plans']:
            context += "\n## Available Plans:\n"
            for p in db_data['plans'][:2]:
                limit = f" (₹{p.get('annual_limit_inr')})" if p.get('annual_limit_inr') else ""
                context += f"\n- {p.get('insurer_name')} - {p.get('plan_name')}{limit}"
        
        prompt = f"""You are a pharmaceutical information assistant. Answer this query clearly and concisely (2-3 sentences).

Query: "{query}"
Query Intent: {intent}

Data Retrieved:
{context}

Provide a direct, helpful answer based on the data above. Be specific with drug names, pricing, coverage levels, and plan names when available."""

        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[Synthesis] Gemini failed: {e}, using fallback")
        return format_fallback_answer(kg_data, db_data, intent)


def format_fallback_answer(kg_data: Dict, db_data: Dict, intent: str) -> str:
    """Format answer when Gemini synthesis fails."""
    lines = []
    
    if kg_data.get('nodes'):
        for n in kg_data['nodes'][:2]:
            lines.append(f"**{n.get('id')}** ({n.get('node_type')}): {n.get('therapeutic_class', 'N/A')}")
            if n.get('mrp_inr'):
                lines.append(f"  MRP: ₹{n['mrp_inr']}")
    
    if db_data.get('coverage'):
        for c in db_data['coverage'][:2]:
            tier = c.get('tier', '?')
            prior = 'Yes' if c.get('prior_auth') else 'No'
            lines.append(f"**{c.get('drug_name')}**: Tier {tier}, Prior Auth: {prior}")
    
    if lines:
        return "\n".join(lines)
    else:
        return "No specific information found for this query. Please try asking about a specific drug name or coverage type."


def full_query_pipeline(query: str, db) -> Dict[str, Any]:
    """
    Complete intelligent query pipeline:
    1. Analyze intent
    2. Retrieve from multiple sources
    3. Synthesize answer using LLM
    """
    q = (query or "").strip()
    if not q:
        return {"error": "Query is required", "status": "error"}
    
    try:
        # Step 1: Analyze intent
        analysis = analyze_query_intent(q)
        intent = analysis.get('intent', 'general')
        entities = analysis.get('entities', [])
        confidence = analysis.get('confidence', 0.0)
        
        # Check if this is a non-medical or low-confidence query
        if intent == 'non_medical' or confidence == 0.0:
            return {
                "status": "success",
                "query": q,
                "intent": intent,
                "answer": "I'm a pharmaceutical information assistant. I can help with questions about:\n• Drug coverage and reimbursement\n• Insurance plans and pricing\n• Drug mechanisms and side effects\n• Dosage and treatment guidelines\n\nPlease ask about a specific drug, coverage, or insurance-related topic.",
                "sources": ["System"],
                "mode": "clarification",
                "data_retrieved": {
                    "kg_nodes": 0,
                    "db_coverage": 0,
                    "db_plans": 0
                }
            }
        
        # Step 2: Multi-source retrieval (only if we have entities or medical intent)
        kg_data = retrieve_from_kg(q, entities)
        db_data = retrieve_from_db(q, entities, db)
        
        # Check if we found anything meaningful
        has_data = bool(kg_data['nodes'] or db_data['coverage'])
        
        if not has_data and not entities:
            return {
                "status": "success",
                "query": q,
                "intent": intent,
                "answer": "I couldn't find specific information for that query. Please try asking about:\n• Specific drug names (e.g., 'Metformin', 'Aspirin')\n• Coverage details (e.g., 'Is insulin covered?')\n• Insurance plans or pricing information",
                "sources": ["System"],
                "mode": "clarification",
                "data_retrieved": {
                    "kg_nodes": 0,
                    "db_coverage": 0,
                    "db_plans": 0
                }
            }
        
        # Step 3: Synthesize answer using LLM
        answer = synthesize_answer(q, kg_data, db_data, intent)
        
        # Build sources list
        sources_cited = []
        if kg_data['nodes']:
            sources_cited.append("Knowledge Graph")
        if db_data['coverage'] or db_data['plans']:
            sources_cited.append("Insurance Database")
        
        if not sources_cited:
            sources_cited = ["Query Analysis"]
        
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
    except Exception as e:
        print(f"[Pipeline] Error: {e}")
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "query": q,
            "error": f"Pipeline error: {str(e)}"
        }

