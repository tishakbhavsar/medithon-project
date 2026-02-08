"""
Dynamic KG-Enriched RAG Pipeline
Adds missing drugs from ingestion pipeline (NLEM, CDSCO, JAN Aushadhi)
automatically to the Knowledge Graph
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List
import chromadb
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

ROOT = Path(__file__).resolve().parents[1]

print("\n[PIPELINE+RAG+DYNAMIC-KG] Initializing...\n")

# ============================================================================
# 1. LOAD PRIMARY DATA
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

# ============================================================================
# 2. LOAD INGESTION DATA (NLEM, CDSCO, JAN Aushadhi, WHO Guidelines)
# ============================================================================

ingestion_data = {}
try:
    # Load NLEM data (National List of Essential Medicines)
    nlem_file = ROOT / "data" / "ingested" / "nlem_2022_test.json"
    if nlem_file.exists():
        with open(nlem_file) as f:
            nlem_data = json.load(f)
            ingestion_data['nlem'] = nlem_data
            print(f"✓ NLEM Data: {len(nlem_data)} entries")
    
    # Load CDSCO approvals
    cdsco_file = ROOT / "data" / "ingested" / "cdsco_approvals_test.json"
    if cdsco_file.exists():
        with open(cdsco_file) as f:
            cdsco_data = json.load(f)
            ingestion_data['cdsco'] = cdsco_data
            print(f"✓ CDSCO Data: {len(cdsco_data)} entries")
    
    # Load JAN Aushadhi data
    jan_file = ROOT / "data" / "ingested" / "jan_aushadhi_test.json"
    if jan_file.exists():
        with open(jan_file) as f:
            jan_data = json.load(f)
            ingestion_data['jan'] = jan_data
            print(f"✓ JAN Aushadhi Data: {len(jan_data)} entries")
    
    # Load WHO guidelines
    who_file = ROOT / "data" / "ingested" / "who_guidelines_test.json"
    if who_file.exists():
        with open(who_file) as f:
            who_data = json.load(f)
            ingestion_data['who'] = who_data
            print(f"✓ WHO Guidelines: {len(who_data)} entries")
except Exception as e:
    print(f"⚠ Ingestion data partial load: {e}")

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
# 3. RAG SETUP
# ============================================================================

chroma_client = None
rag_collection = None
try:
    chroma_client = chromadb.Client()
    rag_collection = chroma_client.create_collection(
        name="medithon_kg",
        metadata={"hnsw:space": "cosine"}
    )
    
    documents = []
    metadatas = []
    ids = []
    
    for i, node in enumerate(kg_nodes):
        node_id = node.get('id', f'node_{i}')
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
            'mrp_inr': str(node.get('mrp_inr', 'N/A')),
            'from_kg': 'true'
        })
        ids.append(f"kg_{i}")
    
    if documents:
        rag_collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        print(f"✓ RAG/ChromaDB: {len(documents)} KG nodes indexed")
except Exception as e:
    print(f"⚠ RAG initialization failed: {e}")
    rag_collection = None

# ============================================================================
# 4. GEMINI LLM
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
# 5. DYNAMIC KG FUNCTIONS
# ============================================================================

def enrich_kg_from_ingestion(entity_name: str) -> Dict[str, Any]:
    """
    Search ingestion pipeline for missing entity and create KG node.
    Returns enriched drug data from NLEM, CDSCO, etc.
    """
    entity_lower = entity_name.lower()
    enriched_data = {
        'id': entity_name,
        'node_type': 'drug',
        'mrp_inr': None,
        'therapeutic_class': None,
        'moa': None,
        'from_ingestion': False,
        'ingestion_sources': []
    }
    
    # Search NLEM for category
    if 'nlem' in ingestion_data:
        for item in ingestion_data['nlem']:
            rxcui = str(item.get('drug_rxcui', '')).lower()
            # Try to match by RxCUI or category keyword
            if entity_lower in item.get('nlem_category', '').lower():
                enriched_data['therapeutic_class'] = item.get('nlem_category')
                enriched_data['ingestion_sources'].append(f"NLEM-2022: {item.get('nlem_category')}")
                enriched_data['from_ingestion'] = True
                break
    
    # Search CDSCO for therapeutic indications
    if 'cdsco' in ingestion_data:
        for item in ingestion_data['cdsco']:
            indications = item.get('approved_indications', [])
            for indication in indications:
                if entity_lower in indication.lower() or indication.lower() in entity_lower:
                    if not enriched_data['therapeutic_class']:
                        enriched_data['therapeutic_class'] = indication
                    enriched_data['ingestion_sources'].append(f"CDSCO: Approved for {indication}")
                    enriched_data['from_ingestion'] = True
    
    # Search JAN Aushadhi for pricing/category
    if 'jan' in ingestion_data:
        for item in ingestion_data['jan']:
            item_name = item.get('medicine_name', '').lower()
            if item_name and (entity_lower in item_name or item_name in entity_lower):
                if item.get('unit_price'):
                    enriched_data['mrp_inr'] = item.get('unit_price')
                if item.get('category'):
                    enriched_data['therapeutic_class'] = item.get('category')
                enriched_data['ingestion_sources'].append(f"JAN Aushadhi: ₹{item.get('unit_price')}")
                enriched_data['from_ingestion'] = True
                break
    
    # Search WHO guidelines
    if 'who' in ingestion_data:
        for item in ingestion_data['who']:
            item_name = item.get('medicine_name', '').lower()
            if item_name and (entity_lower in item_name or item_name in entity_lower):
                if item.get('therapeutic_class'):
                    enriched_data['therapeutic_class'] = item.get('therapeutic_class')
                enriched_data['ingestion_sources'].append(f"WHO Guidelines: {item.get('indication')}")
                enriched_data['from_ingestion'] = True
                break
    
    return enriched_data if enriched_data['from_ingestion'] else None


def add_to_rag(node: Dict[str, Any]) -> None:
    """Dynamically add node to RAG collection."""
    if not rag_collection:
        return
    
    try:
        node_id = node.get('id', 'unknown')
        text_parts = [
            node_id,
            node.get('node_type', ''),
            node.get('therapeutic_class', ''),
            node.get('moa', ''),
            str(node.get('mrp_inr', ''))
        ]
        text = ' '.join(p for p in text_parts if p)
        
        rag_collection.add(
            documents=[text],
            metadatas=[{
                'id': node_id,
                'node_type': node.get('node_type', ''),
                'therapeutic_class': node.get('therapeutic_class', ''),
                'mrp_inr': str(node.get('mrp_inr', 'N/A')),
                'from_kg': 'false',
                'from_ingestion': 'true'
            }],
            ids=[f"enriched_{node_id}"]
        )
    except Exception as e:
        print(f"[RAG Enrichment Error] {e}")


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
                node_id = meta.get('id')
                # Try to find in KG first
                found = False
                for node in kg_nodes:
                    if node.get('id') == node_id:
                        rag_results.append(node)
                        found = True
                        break
                
                # If not in KG, it might be enriched - create a synthetic node
                if not found and meta.get('from_ingestion') == 'true':
                    synthetic_node = {
                        'id': node_id,
                        'node_type': meta.get('node_type'),
                        'therapeutic_class': meta.get('therapeutic_class'),
                        'mrp_inr': meta.get('mrp_inr') if meta.get('mrp_inr') != 'N/A' else None,
                        'from_ingestion': True
                    }
                    rag_results.append(synthetic_node)
        
        return rag_results
    except Exception as e:
        print(f"[RAG Error] {e}")
        return []


def search_kg(entities: List[str]) -> List[Dict]:
    """Exact/substring search on KG."""
    results = []
    for entity in entities:
        entity_lower = entity.lower()
        for node in kg_nodes:
            if entity_lower == node.get('id', '').lower() or entity_lower in node.get('id', '').lower():
                results.append(node)
                break
    return results


def search_insurance_db(entities: List[str]) -> List[Dict]:
    """Search Insurance Database."""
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
    """Gemini synthesis with enrichment indicators."""
    if not gemini_available:
        return format_answer_simple(kg_data, db_data, rag_data)
    
    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        
        context = "SOURCES:\n"
        
        # RAG results
        if rag_data:
            context += "\nSemantic Match (RAG):\n"
            for item in rag_data[:3]:
                from_ingestion = " [From Ingestion Pipeline]" if item.get('from_ingestion') else ""
                context += f"- {item.get('id')} ({item.get('node_type')}): {item.get('therapeutic_class', 'N/A')}{from_ingestion}\n"
                if item.get('mrp_inr') and item.get('mrp_inr') != 'N/A':
                    context += f"  Price: ₹{item.get('mrp_inr')}\n"
        
        # KG results
        if kg_data:
            context += "\nKnowledge Graph:\n"
            for item in kg_data[:2]:
                context += f"- {item.get('id')} ({item.get('node_type')}): {item.get('therapeutic_class', 'N/A')}\n"
                if item.get('mrp_inr'):
                    context += f"  Price: ₹{item.get('mrp_inr')}\n"
        
        # Insurance coverage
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

Answer based on all available data. Include information from enriched sources when available."""
        
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"[Synthesis Error] {e}")
        return format_answer_simple(kg_data, db_data, rag_data)


def format_answer_simple(kg_data: List[Dict], db_data: List[Dict], rag_data: List[Dict] = None) -> str:
    """Fallback formatting."""
    lines = []
    
    if rag_data:
        for item in rag_data[:2]:
            from_ingestion = " [Enriched]" if item.get('from_ingestion') else ""
            lines.append(f"**{item.get('id')}** ({item.get('node_type')}){from_ingestion}")
            if item.get('therapeutic_class'):
                lines.append(f"  Class: {item.get('therapeutic_class')}")
            if item.get('mrp_inr') and item.get('mrp_inr') != 'N/A':
                lines.append(f"  MRP: ₹{item.get('mrp_inr')}")
    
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
    
    return '\n'.join(lines) if lines else "No data found"


def process_query(query: str) -> Dict[str, Any]:
    """Main query pipeline with dynamic KG enrichment."""
    q = (query or "").strip()
    if not q:
        return {"status": "error", "error": "Query required"}
    
    # Medical query detection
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
    
    # Extract entities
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
    rag_results = search_rag(q, top_k=3)
    kg_results = search_kg(entities)
    db_results = search_insurance_db(entities)
    
    # If not found in primary sources, enrich from ingestion
    enriched_nodes = []
    enriched_sources = []
    
    for entity in entities:
        if not any(entity.lower() in str(r.get('id', '')).lower() for r in kg_results + rag_results):
            enriched = enrich_kg_from_ingestion(entity)
            if enriched:
                enriched_nodes.append(enriched)
                add_to_rag(enriched)
                enriched_sources.extend(enriched.get('ingestion_sources', []))
    
    # Combine all results
    all_results = rag_results + kg_results + db_results + enriched_nodes
    
    if all_results:
        answer = synthesize_with_gemini(q, kg_results, db_results, rag_results + enriched_nodes)
        sources = []
        
        if rag_results:
            sources.append("RAG (Semantic Search)")
        if kg_results:
            sources.append("Knowledge Graph")
        if db_results:
            sources.append("Insurance DB")
        if enriched_nodes:
            sources.append("Ingestion Pipeline (Enriched)")
        
        return {
            "status": "success",
            "query": q,
            "answer": answer,
            "sources": sources,
            "mode": "full_pipeline_dynamic_kg",
            "data": {
                "rag_nodes": len(rag_results),
                "kg_nodes": len(kg_results),
                "db_records": len(db_results),
                "enriched_from_ingestion": len(enriched_nodes)
            },
            "enrichment_details": enriched_sources if enriched_sources else None
        }
    else:
        return {
            "status": "success",
            "query": q,
            "answer": f"No data found for {', '.join(entities)}. Check spelling or try searching for related conditions.",
            "sources": ["System"],
            "mode": "no_data"
        }
