"""
Intelligent query handler for arbitrary user queries.
Attempts to use Gemini LLM if available, falls back to rule-based KG/DB search.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any

ROOT = Path(__file__).resolve().parents[1]


def load_json(relpath: str):
    """Load JSON from data directory."""
    p = ROOT / relpath
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def levenshtein(a: str, b: str) -> int:
    """Compute Levenshtein distance between two strings."""
    m, n = len(a), len(b)
    if m == 0:
        return n
    if n == 0:
        return m
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[m][n]


def find_best_kg_match(query: str, kg_nodes: list) -> tuple:
    """
    Find best KG node match using fuzzy matching.
    Returns (node, score) or (None, 0) if no good match.
    """
    q = (query or "").strip().lower()
    if not q:
        return None, 0
    
    def norm(s: str) -> str:
        return ''.join(ch for ch in (s or '').lower() if ch.isalnum())
    
    qn = norm(q)
    best = None
    best_score = 0
    
    for n in kg_nodes:
        nid = n.get('id', '')
        if not nid:
            continue
        
        nidn = norm(nid)
        # Also try individual words from the query
        query_words = qn.split()
        
        # Check if query contains the full node id (partial match)
        if nidn in qn or qn in nidn:
            score = 0.9
        else:
            # Compute Levenshtein similarity
            dist = levenshtein(qn, nidn)
            maxlen = max(len(qn), len(nidn)) or 1
            score = 1 - dist / maxlen
        
        if score > best_score:
            best_score = score
            best = n
    
    return (best, best_score) if best_score >= 0.6 else (None, 0)


def answer_query(query: str, db) -> Dict[str, Any]:
    """
    Answer arbitrary user query using LLM (if available) or fallback to KG/DB.
    
    Args:
        query: User query string
        db: InsuranceDatabase instance
        
    Returns:
        Dict with status, answer, source, and mode
    """
    q = (query or "").strip()
    if not q:
        return {"error": "Query is required"}

    # Try Gemini if API key is available
    gemini_key = os.getenv('GEMINI_API_KEY')
    if gemini_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            kg_data = load_json("data/knowledge_graph_nodes.json")
            drug_names = [n.get('id', '') for n in kg_data if n.get('node_type') == 'Drug']
            kg_summary = f"Available drugs: {', '.join(drug_names[:30])}"
            
            prompt = f"""You are an intelligent healthcare assistant for a pharmaceutical knowledge system.
{kg_summary}

User Query: {q}

Provide a helpful, evidence-based answer. If the query is about drugs or medical topics, cite relevant data from the knowledge base.
Keep response concise (2-3 sentences max) and professional."""

            response = model.generate_content(prompt)
            answer = response.text.strip()
            
            return {
                "status": "success",
                "query": q,
                "answer": answer,
                "source": "Gemini LLM + Knowledge Graph",
                "mode": "llm"
            }
        except Exception as e:
            # Fall through to rule-based fallback
            print(f"Gemini query failed: {e}")

    # Fallback 1: Rule-based KG search with fuzzy matching
    kg_nodes = load_json("data/knowledge_graph_nodes.json")
    kg_edges = load_json("data/knowledge_graph_edges.json")

    node, score = find_best_kg_match(q, kg_nodes)
    
    if node and score >= 0.6:
        answer_lines = [f"**{node.get('id')}** — {node.get('node_type', 'Entity')}"]
        if node.get('therapeutic_class'):
            answer_lines.append(f"Class: {node['therapeutic_class']}")
        if node.get('mrp_inr'):
            answer_lines.append(f"MRP: ₹{node['mrp_inr']}")
        if node.get('jan_aushadhi_price'):
            answer_lines.append(f"Jan Aushadhi: ₹{node['jan_aushadhi_price']}")
        
        # Find related edges (targets, pathways, etc)
        outgoing = [e for e in kg_edges if e.get('source') == node.get('id')]
        if outgoing:
            targets = [e.get('target', '') for e in outgoing if e.get('relationship') == 'TARGETS']
            if targets:
                answer_lines.append(f"Targets: {', '.join(targets[:3])}")
        
        return {
            "status": "success",
            "query": q,
            "answer": "\n".join(answer_lines),
            "source": "Knowledge Graph (fuzzy match)",
            "mode": "kg"
        }

    # Fallback 2: Search drug names in DB with fuzzy
    try:
        rows = db.cursor.execute(
            "SELECT DISTINCT drug_name, category FROM formulary_drugs LIMIT 100"
        ).fetchall()
        
        best_match = None
        best_score = 0
        
        for r in rows:
            dname = r['drug_name']
            qn = ''.join(ch for ch in q.lower() if ch.isalnum())
            dn = ''.join(ch for ch in (dname or '').lower() if ch.isalnum())
            
            if qn in dn or dn in qn:
                best_score = 0.9
                best_match = r
                break
            
            dist = levenshtein(qn, dn)
            maxlen = max(len(qn), len(dn)) or 1
            score = 1 - dist / maxlen
            
            if score > best_score:
                best_score = score
                best_match = r
        
        if best_match and best_score >= 0.6:
            dname = best_match['drug_name']
            # Get coverage info
            coverage = db.cursor.execute(
                "SELECT plan_id, tier, prior_auth FROM formulary_drugs WHERE drug_name = ? LIMIT 1",
                (dname,)
            ).fetchone()
            
            answer = f"{dname} ({best_match['category']})"
            if coverage:
                answer += f" — Covered: Tier {coverage['tier'] or 'N/A'}, Prior Auth: {'Required' if coverage['prior_auth'] else 'Not required'}"
            
            return {
                "status": "success",
                "query": q,
                "answer": answer,
                "source": "Insurance Database",
                "mode": "db"
            }
    except Exception as e:
        print(f"DB search error: {e}")

    # Fallback 3: Acknowledgment + suggestions
    return {
        "status": "clarification",
        "query": q,
        "message": "I can help with pharmaceutical and insurance queries. Try asking about:",
        "suggestions": [
            "Drug names and their coverage (e.g., 'Metformin coverage')",
            "Insurance plan details",
            "Drug categories (e.g., 'diabetes medications')",
            "Pricing and affordability"
        ],
        "source": "Fallback Handler",
        "mode": "fallback"
    }
