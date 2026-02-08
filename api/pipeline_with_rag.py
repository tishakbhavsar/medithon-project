"""
RAG-Enhanced MediThon Query Pipeline
Adds semantic search to KG + Insurance DB + Gemini synthesis
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List
import chromadb

ROOT = Path(__file__).resolve().parents[1]

print("\n[PIPELINE+RAG] Initializing...\n")

# ============================================================================
# 1. LOAD DATA
# ============================================================================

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
# 2. RAG SETUP (ChromaDB with KG embeddings)
# ============================================================================

chroma_client = None
rag_collection = None
try:
    # Create in-memory ChromaDB client
    chroma_client = chromadb.Client()
    
    # Create collection for KG nodes
    rag_collection = chroma_client.create_collection(
        name="medithon_kg",
        metadata={"hnsw:space": "cosine"}
    )
    
    # Embed all KG nodes
    documents = []
    metadatas = []
    ids = []
    
    for i, node in enumerate(kg_nodes):
        node_id = node.get('id', f'node_{i}')
        # Create searchable text from node properties
        text_parts = [
            node_id,
            node.get('node_type', ''),
            node.get('therapeutic_class', ''),
            node.get('moa', ''),
            str(node.get('mrp_inr', ''))
        ]
        text = ' '.join(p for p in text_parts if p)
        
        documents.append(text)
        metadatas.append({
            'id': node_id,
            'node_type': node.get('node_type', ''),
            'therapeutic_class': node.get('therapeutic_class', ''),
            'mrp_inr': str(node.get('mrp_inr', 'N/A'))
        })
        ids.append(f"kg_{i}")
    
    # Add to ChromaDB
    if documents:
        rag_collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        print(f"✓ RAG/ChromaDB: {len(documents)} KG nodes indexed for semantic search")
    else:
        print(f"⚠ RAG: No documents to index")
except Exception as e:
    print(f"⚠ RAG initialization failed: {e}")
    rag_collection = None

# ============================================================================
# 3. GEMINI LLM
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
        print(f"⚠ Gemini: No API key")
except Exception as e:
    print(f"⚠ Gemini: {e}")

print("\n" + "="*70 + "\n")

# ============================================================================
# 4. QUERY PIPELINE WITH RAG
# ============================================================================

def search_rag(query: str, top_k: int = 3) -> List[Dict]:
    """Semantic search using ChromaDB RAG."""
    if not rag_collection:
        return []
    
    try:
        results = rag_collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        rag_results = []
        if results and results['metadatas'] and len(results['metadatas']) > 0:
            for meta in results['metadatas'][0]:
                # Find full node data
                node_id = meta.get('id')
                for node in kg_nodes:
                    if node.get('id') == node_id:
                        rag_results.append(node)
                        break
        
        return rag_results
    except Exception as e:
        print(f"[RAG Error] {e}")
        return []


def search_kg(entities: List[str]) -> List[Dict]:
    """Exact/substring search on KG for drug names."""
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


def synthesize_with_gemini(query: str, kg_data: List[Dict], db_data: List[Dict], rag_data: List[Dict]) -> str:
    """Use Gemini to synthesize answer from multiple sources."""
    if not gemini_available:
        return format_answer_simple(kg_data, db_data, rag_data)
    
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        context = "SOURCES:\n"
        
        # Add RAG results (semantic match)
        if rag_data:
            context += "\nSemantic Match (RAG):\n"
            for item in rag_data[:3]:
                context += f"- {item.get('id')} ({item.get('node_type')}): {item.get('therapeutic_class', 'N/A')}\n"
                if item.get('mrp_inr'):
                    context += f"  Price: ₹{item.get('mrp_inr')}\n"
        
        # Add KG results
        if kg_data:
            context += "\nKnowledge Graph:\n"
            for item in kg_data[:2]:
                context += f"- {item.get('id')} ({item.get('node_type')}): {item.get('therapeutic_class', 'N/A')}\n"
                if item.get('mrp_inr'):
                    context += f"  Price: ₹{item.get('mrp_inr')}\n"
        
        # Add Insurance coverage
        if db_data:
            context += "\nInsurance Coverage:\n"
            for item in db_data[:3]:
                tier = item.get('tier', '?')
                prior = 'Yes' if item.get('prior_auth') else 'No'
                context += f"- {item.get('drug_name')}: Tier {tier}, Prior Auth: {prior}\n"
        
        prompt = f"""Answer this pharmaceutical question concisely (2-3 sentences):

Query: {query}

Data:
{context}

Answer based on all available data. Prioritize information from semantic matches (RAG results)."""
        
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[Synthesis Error] {e}")
        return format_answer_simple(kg_data, db_data, rag_data)


def format_answer_simple(kg_data: List[Dict], db_data: List[Dict], rag_data: List[Dict] = None) -> str:
    """Fallback formatting without Gemini."""
    lines = []
    
    # RAG results first (semantic match)
    if rag_data:
        for item in rag_data[:2]:
            lines.append(f"**{item.get('id')}** ({item.get('node_type')})")
            if item.get('therapeutic_class'):
                lines.append(f"  Class: {item.get('therapeutic_class')}")
            if item.get('mrp_inr'):
                lines.append(f"  MRP: ₹{item.get('mrp_inr')}")
    
    # KG results
    for item in kg_data[:2]:
        lines.append(f"**{item.get('id')}** ({item.get('node_type')})")
        if item.get('therapeutic_class'):
            lines.append(f"  Class: {item.get('therapeutic_class')}")
        if item.get('mrp_inr'):
            lines.append(f"  MRP: ₹{item.get('mrp_inr')}")
    
    # Insurance results
    for item in db_data[:2]:
        tier = item.get('tier', '?')
        prior = 'Yes' if item.get('prior_auth') else 'No'
        lines.append(f"**{item.get('drug_name')}**: Tier {tier}, Prior Auth: {prior}")
    
    return '\n'.join(lines) if lines else "No data found"


def process_query(query: str) -> Dict[str, Any]:
    """Main query pipeline with RAG integration."""
    q = (query or "").strip()
    if not q:
        return {"status": "error", "error": "Query required"}
    
    # Detect medical query
    medical_keywords = {'drug', 'medicine', 'coverage', 'insurance', 'cost', 'price', 'tier', 'pmjay', 'formulary', 'pharmacy', 'health', 'treatment', 'dose', 'symptom', 'disease', 'therapy'}
    is_medical = any(kw in q.lower() for kw in medical_keywords)
    
    if not is_medical:
        return {
            "status": "success",
            "query": q,
            "answer": "I'm a pharmaceutical assistant. Ask about drugs, coverage, pricing, or insurance.",
            "sources": ["System"],
            "mode": "non_medical"
        }
    
    # Extract entities (capitalized words)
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
    rag_results = search_rag(q, top_k=3)  # Semantic search on query
    kg_results = search_kg(entities)      # Exact match on entities
    db_results = search_insurance_db(entities)  # Insurance coverage
    
    # Combine sources
    all_results = rag_results + kg_results + db_results
    
    # Synthesize answer
    if all_results:
        answer = synthesize_with_gemini(q, kg_results, db_results, rag_results)
        sources = []
        if rag_results:
            sources.append("RAG (Semantic Search)")
        if kg_results:
            sources.append("Knowledge Graph")
        if db_results:
            sources.append("Insurance DB")
        
        return {
            "status": "success",
            "query": q,
            "answer": answer,
            "sources": sources,
            "mode": "full_pipeline_rag",
            "data": {
                "rag_nodes": len(rag_results),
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
