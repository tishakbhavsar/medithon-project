from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import json
from pathlib import Path
import sys

# Add api dir to path for imports
sys.path.insert(0, os.path.dirname(__file__))

import importlib.util
from pipeline_dynamic_kg import process_query

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

app = FastAPI(title="MediThon API - Minimal Backend")

# Allow frontend dev server
# For local development allow Vite dev server origins. Using '*' is acceptable for dev only.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def _load_insurance_db():
    """Lazy-load InsuranceDatabase from file to avoid importing package init."""
    db_path = ROOT / "phase6_admin_financial" / "database" / "insurance_database.py"
    spec = importlib.util.spec_from_file_location("insurance_database", str(db_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    InsuranceDatabase = getattr(mod, "InsuranceDatabase")
    return InsuranceDatabase(str(DATA_DIR / "insurance_data.db"))

# Instantiate lazily
db = _load_insurance_db()


def _load_json(relpath: str):
    p = ROOT / relpath
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/api/kg/nodes")
def kg_nodes():
    nodes = _load_json("data/knowledge_graph_nodes.json")
    return JSONResponse(content=nodes)


@app.get("/api/kg/edges")
def kg_edges():
    edges = _load_json("data/knowledge_graph_edges.json")
    return JSONResponse(content=edges)


@app.api_route("/api/pdfs/{pdf_name}", methods=["GET", "HEAD"])
def get_pdf(pdf_name: str):
    # Prevent path traversal
    safe_name = os.path.basename(pdf_name)
    pdf_path = DATA_DIR / "pdfs" / safe_name
    if not pdf_path.exists():
        # try nested insurers folder
        pdf_path = DATA_DIR / "pdfs" / safe_name
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(path=str(pdf_path), media_type="application/pdf", filename=safe_name)


@app.get("/api/drugs")
def search_drugs(name: str = ""):
    if not name:
        return JSONResponse(content={"error": "Query parameter 'name' is required"}, status_code=400)
    results = db.search_drugs(name)
    return JSONResponse(content=results)


@app.get("/api/drugs/{drug_name}/profile")
def drug_profile(drug_name: str):
    # Load KG nodes to find metadata
    nodes = _load_json("data/knowledge_graph_nodes.json")
    node = next((n for n in nodes if n.get("id") == drug_name), None)

    coverage = db.get_coverage_for_drug(drug_name)

    if not node and not coverage:
        raise HTTPException(status_code=404, detail="Drug not found")

    return JSONResponse(content={"node": node, "coverage": coverage})


@app.get("/api/plans")
def list_plans():
    rows = db.cursor.execute("SELECT * FROM insurance_plans").fetchall()
    plans = [dict(r) for r in rows]
    return JSONResponse(content=plans)


@app.get("/api/plans/{plan_id}/coverage")
def plan_coverage(plan_id: int):
    try:
        pdfs = db.get_pdfs_for_plan(plan_id)
        drugs = db.get_formulary_drugs(plan_id)
        return JSONResponse(content={"pdfs": pdfs, "drugs": drugs})
    except Exception:
        raise HTTPException(status_code=500, detail="Error fetching plan coverage")


def _levenshtein(a: str, b: str) -> int:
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


@app.get("/api/drugs/fuzzy")
def fuzzy_drugs(name: str):
    """Return fuzzy matches from KG nodes and DB drug names with similarity scores (0..1)."""
    q = (name or "").lower().strip()
    if not q:
        raise HTTPException(status_code=400, detail="Query parameter 'name' is required")

    # Load KG nodes
    nodes = _load_json("data/knowledge_graph_nodes.json")
    candidates: list[dict] = []

    def norm(s: str) -> str:
        return ''.join(ch for ch in (s or '').lower() if ch.isalnum())

    qn = norm(q)

    # Score KG nodes
    for n in nodes:
        nid = n.get('id')
        if not nid:
            continue
        nidn = norm(nid)
        dist = _levenshtein(qn, nidn)
        maxlen = max(len(qn), len(nidn)) or 1
        score = 1 - dist / maxlen
        candidates.append({
            'source': 'kg',
            'id': nid,
            'node_type': n.get('node_type'),
            'score': round(score, 4)
        })

    # Score DB unique drug names
    try:
        rows = db.cursor.execute("SELECT DISTINCT drug_name FROM formulary_drugs").fetchall()
        for r in rows:
            dn = r['drug_name']
            if not dn:
                continue
            dnn = norm(dn)
            dist = _levenshtein(qn, dnn)
            maxlen = max(len(qn), len(dnn)) or 1
            score = 1 - dist / maxlen
            candidates.append({
                'source': 'db',
                'id': dn,
                'node_type': 'Drug',
                'score': round(score, 4)
            })
    except Exception:
        # If DB query fails, continue with KG-only results
        pass

    # Sort by score desc and return top 10
    candidates.sort(key=lambda x: x['score'], reverse=True)
    best = candidates[:10]
    return JSONResponse(content={'query': name, 'results': best})


@app.get("/api/answer")
def answer_query_endpoint(query: str):
    """
    Robust pharmaceutical query pipeline:
    1. Knowledge Graph search
    2. Insurance DB search
    3. Gemini LLM synthesis
    """
    result = process_query(query)
    return JSONResponse(content=result)



