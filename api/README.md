# Minimal API for frontend integration

Run the minimal FastAPI backend (serves KG JSON, PDFs, and basic DB queries):

Setup and run (macOS):

```bash
# create venv
python3 -m venv .venv
.venv/bin/pip install -r api/requirements.txt

# run server
.venv/bin/uvicorn api.app:app --reload --port 8000
```

Endpoints:

- `GET /api/kg/nodes` → returns `data/knowledge_graph_nodes.json`
- `GET /api/kg/edges` → returns `data/knowledge_graph_edges.json`
- `GET /api/pdfs/{pdf_name}` → serve files from `data/pdfs/`
- `GET /api/drugs?name=...` → database search via `InsuranceDatabase.search_drugs`
- `GET /api/drugs/{drug_name}/profile` → KG node + DB coverage
- `GET /api/plans` → list insurance plans
- `GET /api/plans/{plan_id}/coverage` → PDFs and formulary drugs for plan

Notes:
- CORS enabled for `http://localhost:5173` (Vite dev server).
- This is intentionally minimal — for production, add authentication, input validation, and async DB access.
