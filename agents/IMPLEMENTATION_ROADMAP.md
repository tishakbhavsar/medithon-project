# Implementation Roadmap: Gemini + Multi-Source RAG System

## Current Status ✅
- [x] Basic RAG agent with ChromaDB (31 documents from knowledge graph)
- [x] Vector embedding model (all-MiniLM-L6-v2)
- [x] Knowledge graph (40 nodes, 32 edges)
- [x] Insurance database with pricing data

## Phase 1: Data Ingestion Infrastructure (Days 1-3)

### Priority 1: PDF Ingestion for Clinical Guidelines
**Files to create:**
- `agents/ingestion/pdf_ingestor.py`
- `agents/utils/pdf_parser.py`
- `agents/utils/chunking.py`

**What it does:**
1. Parse PDF files (ICMR guidelines, WHO documents)
2. Extract text by sections (Introduction, Recommendations, etc.)
3. Chunk into ~500-token segments for embedding
4. Add metadata (source, year, condition, section)
5. Store in vector DB

**Test with:**
- ICMR Diabetes Guidelines PDF (already have in data/icmr_guidelines/)
- WHO Essential Medicines list

### Priority 2: Insurance Formulary PDF Parsing
**Files to create:**
- `agents/ingestion/formulary_ingestor.py`

**What it does:**
1. Parse formulary PDFs with tables
2. Extract drug names, tiers, PA requirements, copays
3. Create documents per drug with coverage details
4. Add metadata (insurer, tier, limits)
5. Store in vector DB under 'formularies' collection

**Test with:**
- Sample formulary PDF we created (67 drugs)

### Priority 3: Web Scraping for Regulatory Data
**Files to create:**
- `agents/ingestion/web_scraper.py`

**What it does:**
1. Scrape CDSCO website for drug approvals
2. Scrape Jan Aushadhi portal for updated pricing
3. Extract and structure data
4. Store in vector DB under 'regulatory' collection

---

## Phase 2: Enhanced RAG Agent (Days 4-5)

### Expand Vector DB Collections
**File to update:**
- `agents/enhanced_rag_agent.py` (new version of rag_agent.py)

**New collections:**
```python
collections = {
    'drugs': ...,           # Existing - drug profiles
    'guidelines': ...,      # Existing - clinical guidelines
    'trials': ...,          # Existing - clinical trials
    'regulatory': ...,      # Existing - regulatory info
    'formularies': ...,     # NEW - insurance formularies
    'drug_labels': ...,     # NEW - detailed drug information
    'clinical_docs': ...',  # NEW - full guideline PDFs
}
```

### Advanced Search Features
1. **Hybrid search** - Vector + metadata filters
2. **Multi-collection search** - Search across collections with weights
3. **Contextual reranking** - Better result ordering

---

## Phase 3: Gemini Integration (Days 6-8)

### Step 1: Get Gemini API Key
1. Visit: https://makersuite.google.com/app/apikey
2. Create API key
3. Store in `.env` file:
   ```
   GEMINI_API_KEY=your_key_here
   ```

### Step 2: Install Gemini SDK
```bash
pip install google-generativeai python-dotenv
```

### Step 3: Create Gemini Decider Agent
**File to create:**
- `agents/gemini_decider_agent.py`

**Core functionality:**
```python
class GeminiDeciderAgent:
    def analyze_query(self, user_query):
        """Gemini analyzes query and returns structured analysis"""
        # Returns: intent, entities, required_sources, complexity
        
    def execute_retrieval(self, analysis):
        """Based on analysis, query RAG and/or graph"""
        # Calls: enhanced_rag_agent.search() and/or graph queries
        
    def synthesize_response(self, query, data):
        """Gemini combines data and generates natural language response"""
        # Returns: formatted answer with citations
```

### Step 4: Prompt Engineering
**File to create:**
- `agents/prompts/gemini_prompts.py`

**Prompts needed:**
1. **Analysis prompt** - Extract intent, entities, required sources
2. **Synthesis prompt** - Combine data into coherent answer
3. **Tool calling definitions** - Define available tools for Gemini

---

## Phase 4: Testing & Demo (Days 9-10)

### Create Comprehensive Test Suite
**File to create:**
- `agents/test_gemini_system.py`

**Test scenarios:**
1. Simple retrieval: "What is Metformin?"
2. Complex comparison: "Compare Metformin vs Sitagliptin"
3. Guideline query: "What do ICMR guidelines say about diabetes?"
4. Safety check: "Can I take Aspirin with Ibuprofen?"
5. Cost-coverage: "Cheapest diabetes drug covered by HDFC?"
6. Evidence-based: "Best first-line therapy for hypertension?"

### Create Interactive Demo
**File to create:**
- `agents/demo_gemini_system.py`

**Features:**
- Conversational interface
- Shows Gemini's reasoning (analysis phase)
- Shows data retrieval (RAG + graph results)
- Shows final synthesized response
- Displays sources cited

---

## Quick Start Implementation Order

### Day 1: PDF Ingestion Foundation
```bash
# Create basic PDF ingestor
python agents/ingestion/pdf_ingestor.py data/icmr_guidelines/diabetes.pdf

# Verify documents in vector DB
python agents/check_vector_db_stats.py
```

### Day 2: Test Expanded RAG
```bash
# Test searching clinical documents
python agents/test_enhanced_rag.py
```

### Day 3: Gemini API Setup
```bash
# Install dependencies
pip install google-generativeai python-dotenv

# Test basic Gemini connection
python agents/test_gemini_connection.py
```

### Day 4: Gemini Decider Agent v1
```bash
# Simple version that routes to RAG or graph
python agents/gemini_decider_agent.py
```

### Day 5: Full Integration
```bash
# End-to-end demo
python agents/demo_gemini_system.py
```

---

## Data Sources Priority

### Must Have (Week 1)
1. ✅ Knowledge graph data (done)
2. 📄 ICMR clinical guidelines PDFs (have files, need ingestion)
3. 📄 Insurance formulary PDFs (have sample, need more)
4. 🌐 Jan Aushadhi pricing (scrape)

### Should Have (Week 2)
5. 📄 DailyMed drug labels (API integration)
6. 🌐 CDSCO approvals (scrape)
7. 📄 WHO guidelines (parse PDFs)

### Nice to Have (Week 3+)
8. 📚 PubMed abstracts (API integration)
9. 📄 More insurance formularies (scrape)
10. 🌐 Drug interaction databases

---

## Technical Decisions

### Vector DB: ChromaDB ✅
**Why:** Already working, persistent storage, easy to use
**Alternative:** Pinecone (if need cloud hosting later)

### Embedding Model: all-MiniLM-L6-v2 ✅
**Why:** Fast, good quality, runs locally
**Alternative:** text-embedding-ada-002 (OpenAI, costs money)

### LLM: Gemini 1.5 Flash ✅
**Why:** Free tier, fast, good quality, function calling
**Alternative:** GPT-4 (costs money), Claude (no free tier)

### Knowledge Graph: NetworkX ➡️ Neo4j (later)
**Now:** NetworkX (works, in-memory)
**Later:** Neo4j (production, persistent, scalable)

---

## Risk Mitigation

### Risk 1: Gemini API Rate Limits
**Mitigation:** 
- Implement caching for common queries
- Use free tier for development
- Upgrade to paid tier for production

### Risk 2: PDF Parsing Quality
**Mitigation:**
- Test with multiple PDF parsers (pdfplumber, PyPDF2, camelot)
- Manual validation of parsed content
- Fallback to OCR if needed

### Risk 3: Vector DB Size Growth
**Mitigation:**
- Chunk documents efficiently (~500 tokens)
- Remove duplicates
- Archive old/unused collections

### Risk 4: Retrieval Accuracy
**Mitigation:**
- Test with diverse queries
- Tune embedding model if needed
- Implement reranking for better results
- Get user feedback and iterate

---

## Success Criteria

### Functional Requirements
- [ ] System can answer 20+ different query types
- [ ] Retrieval accuracy >85% (verified with test set)
- [ ] Response time <5 seconds for complex queries
- [ ] Proper source citations in all responses
- [ ] Handles ambiguous queries gracefully

### Data Requirements
- [ ] 200+ documents ingested from multiple sources
- [ ] 5+ different data source types integrated
- [ ] Metadata properly extracted and stored
- [ ] No duplicate content in vector DB

### User Experience
- [ ] Natural conversational interface
- [ ] Clear explanation of reasoning
- [ ] Easy to understand responses
- [ ] Confidence scores shown (when applicable)

---

## Next Immediate Steps

### Step 1: Verify Current System
```bash
# Check what we have
python agents/demo_quick_test.py
```

### Step 2: Create PDF Ingestor Skeleton
```bash
# Create basic structure
touch agents/ingestion/__init__.py
touch agents/ingestion/pdf_ingestor.py
touch agents/utils/pdf_parser.py
touch agents/utils/chunking.py
```

### Step 3: Test with One PDF
```bash
# Parse one ICMR guideline
python agents/ingestion/pdf_ingestor.py --input data/icmr_guidelines/diabetes.pdf
```

### Step 4: Get Gemini API Key
- Go to https://makersuite.google.com/app/apikey
- Create key
- Test connection

### Step 5: Build First Gemini Integration
```bash
# Simple query analysis test
python agents/test_gemini_analysis.py "What is Metformin?"
```

---

## Resources Needed

### Python Packages
```bash
pip install google-generativeai  # Gemini API
pip install python-dotenv        # Environment variables
pip install pdfplumber           # PDF parsing (already have)
pip install camelot-py[cv]       # Table extraction from PDFs
pip install beautifulsoup4       # Web scraping (already have)
pip install requests             # HTTP requests (already have)
```

### API Keys
1. **Gemini API** - Free at https://makersuite.google.com/app/apikey
2. **(Optional) PubMed API** - Free, no key needed
3. **(Optional) DailyMed** - Free, no key needed

### Data Files
1. ICMR guidelines PDFs (already have some)
2. Insurance formulary PDFs (need to collect more)
3. WHO guidelines (can download)

---

## Timeline Summary

| Phase | Duration | Deliverable |
|-------|----------|-------------|
| Phase 1: Data Ingestion | 3 days | PDF + web scraping working, 200+ docs in vector DB |
| Phase 2: Enhanced RAG | 2 days | Multi-collection search, advanced features |
| Phase 3: Gemini Integration | 3 days | Gemini decider agent working end-to-end |
| Phase 4: Testing & Demo | 2 days | Comprehensive tests, interactive demo |
| **Total** | **10 days** | **Production-ready system** |

---

## Let's Start! 🚀

**Ready to begin with Phase 1.1: PDF Ingestion?**

Next command:
```bash
# Create the ingestion infrastructure
mkdir -p agents/ingestion agents/utils agents/prompts
```

Then we'll build the PDF ingestor step by step!
