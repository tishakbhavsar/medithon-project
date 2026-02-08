# Enhanced Two-Agent System with Gemini API + Multi-Source RAG

## Architecture Overview

### Current System (V1)
```
User Query → Rule-Based Decider → RAG (KG only) / Graph Query → Response
```

### New System (V2 - Gemini-Powered)
```
User Query → Gemini Decider Agent → Multi-Source RAG / Graph Query / Hybrid → Gemini Synthesis → Response
```

---

## Component 1: Multi-Source RAG Agent

### Data Sources to Ingest

#### 1. **Knowledge Graph** (Current - ✅ Done)
- Drugs, targets, pathways, trials, guidelines
- Already in vector DB (31 documents)

#### 2. **Clinical Guidelines PDFs** (Phase 4)
- ICMR Diabetes Guidelines
- ICMR Hypertension Guidelines  
- WHO Essential Medicines
- AHA/ACC Cardiovascular Guidelines
- **Action**: Parse PDFs → Chunk into sections → Embed → Vector DB

#### 3. **Insurance Formulary PDFs** (Phase 6)
- HDFC Ergo formulary
- ICICI Lombard formulary
- Star Health formulary
- Policy wordings
- **Action**: Parse tables → Extract drug lists → Embed with metadata → Vector DB

#### 4. **Regulatory Documents** (Phase 5)
- CDSCO drug approvals
- Schedule classifications
- Patent information
- **Action**: Scrape CDSCO website → Extract relevant sections → Embed → Vector DB

#### 5. **Drug Information Leaflets**
- DailyMed drug labels
- RxNorm descriptions
- Mechanism of action details
- **Action**: API calls → Parse XML/JSON → Embed → Vector DB

#### 6. **Research Literature** (Optional)
- PubMed abstracts
- Clinical trial results
- Systematic reviews
- **Action**: PubMed API → Extract abstracts → Embed → Vector DB

#### 7. **Pricing Data** (Phase 6)
- Jan Aushadhi price lists
- MRP databases
- Insurance reimbursement rates
- **Action**: Scrape/API → Structure → Embed with metadata → Vector DB

---

## Component 2: Gemini Decider Agent

### Why Gemini?
1. **Free tier**: 15 requests/minute, 1500 requests/day
2. **Context window**: 32K tokens (enough for complex queries)
3. **Multimodal**: Can handle text + images (future: drug images, charts)
4. **Fast**: ~1-2s response time
5. **Smart**: Better intent understanding than rule-based

### Gemini Agent Responsibilities

#### 1. Query Understanding
```python
User: "What's the cheapest diabetes medication covered by HDFC?"

Gemini analyzes:
- Intent: Cost comparison + Insurance coverage
- Entities: Condition (diabetes), Insurer (HDFC)
- Required data: Pricing + Formulary + Drug class
- Strategy: Hybrid (RAG for drugs + Graph for coverage)
```

#### 2. Data Source Selection
Gemini decides which sources to query:
- **Vector DB collections**: drugs, guidelines, trials, formularies, leaflets
- **Graph queries**: Pricing, coverage, interactions, evidence
- **Hybrid**: When both semantic + structured data needed

#### 3. Query Decomposition
Complex queries broken into sub-queries:
```
User: "Compare metformin and sitagliptin for newly diagnosed diabetes"

Gemini breaks down:
1. Get drug profiles (RAG: drugs, leaflets)
2. Get clinical evidence (RAG: trials, guidelines)  
3. Get pricing (Graph: pricing data)
4. Get side effects (RAG: drug leaflets)
5. Get insurance coverage (Graph: formulary)
→ Synthesize comparison
```

#### 4. Result Synthesis
Gemini combines results from multiple sources:
- RAG results (semantic chunks)
- Graph queries (structured data)
- Formats in natural language
- Cites sources

---

## Implementation Plan

### Phase 1: Data Ingestion Pipeline (Week 1)

#### Task 1.1: PDF Ingestion Service
```python
class PDFIngestionService:
    def ingest_clinical_guideline(self, pdf_path):
        # Parse PDF with pdfplumber
        # Extract sections (Introduction, Recommendations, etc.)
        # Chunk into ~500 token segments
        # Add metadata (source, year, condition)
        # Embed and store in vector DB
        
    def ingest_formulary_pdf(self, pdf_path, insurer_name):
        # Parse tables with pdfplumber/camelot
        # Extract drug names, tiers, PA requirements
        # Create documents per drug
        # Add metadata (insurer, tier, copay)
        # Embed and store
```

#### Task 1.2: Web Scraping Service
```python
class WebScrapingService:
    def scrape_cdsco_approvals(self):
        # Scrape CDSCO website
        # Extract drug approvals, schedules
        # Create documents per drug
        # Add metadata (approval_date, schedule, manufacturer)
        
    def scrape_jan_aushadhi_prices(self):
        # Scrape Jan Aushadhi portal
        # Extract pricing for all drugs
        # Create pricing documents
```

#### Task 1.3: API Integration Service
```python
class APIIngestionService:
    def ingest_dailymed_labels(self, drug_list):
        # Query DailyMed API
        # Parse drug labels XML
        # Extract sections (Indications, Warnings, etc.)
        # Chunk and embed
        
    def ingest_pubmed_abstracts(self, drug_name):
        # Query PubMed API
        # Get recent abstracts
        # Embed abstracts
```

#### Task 1.4: Batch Ingestion Script
```python
# ingest_all_sources.py
def main():
    ingestor = MultiSourceIngestor()
    
    # Clinical guidelines
    ingestor.ingest_pdf_directory("data/icmr_guidelines/")
    
    # Insurance formularies
    ingestor.ingest_formularies([
        ("hdfc_formulary.pdf", "HDFC Ergo"),
        ("icici_formulary.pdf", "ICICI Lombard")
    ])
    
    # Regulatory data
    ingestor.scrape_cdsco()
    ingestor.scrape_jan_aushadhi()
    
    # Drug labels
    drug_list = get_all_drugs_from_graph()
    ingestor.ingest_drug_labels(drug_list)
    
    print(f"Total documents: {ingestor.get_stats()}")
```

### Phase 2: Enhanced RAG Agent (Week 1)

#### Task 2.1: Expand Vector DB Collections
```python
collections = {
    'drugs': ...,           # Current
    'guidelines': ...,      # Current
    'trials': ...,          # Current
    'regulatory': ...,      # Current
    'formularies': ...,     # NEW - Insurance formularies
    'drug_labels': ...,     # NEW - Detailed drug information
    'pricing': ...,         # NEW - Pricing documents
    'literature': ...       # NEW - Research abstracts
}
```

#### Task 2.2: Advanced Search Features
```python
class EnhancedRAGAgent:
    def hybrid_search(self, query, filters=None):
        # Combine vector search + metadata filtering
        # e.g., "diabetes drugs" + filter(nlem=True, insurer="HDFC")
        
    def multi_collection_search(self, query, collections, weights):
        # Search multiple collections
        # Apply weights to balance results
        # e.g., drugs: 0.5, guidelines: 0.3, trials: 0.2
        
    def contextual_reranking(self, results, context):
        # Use cross-encoder to rerank results
        # Given user's context/history
```

### Phase 3: Gemini Decider Agent (Week 2)

#### Task 3.1: Gemini Integration
```python
import google.generativeai as genai

class GeminiDeciderAgent:
    def __init__(self, api_key):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        self.rag_agent = EnhancedRAGAgent()
        self.graph = load_knowledge_graph()
        
    def route_query(self, user_query, conversation_history=None):
        # Step 1: Get Gemini's analysis
        analysis = self._analyze_query_with_gemini(user_query)
        
        # Step 2: Execute data retrieval based on analysis
        results = self._execute_retrieval(analysis)
        
        # Step 3: Synthesize response with Gemini
        response = self._synthesize_with_gemini(
            query=user_query,
            analysis=analysis,
            data=results
        )
        
        return response
```

#### Task 3.2: Gemini Prompt Engineering
```python
ANALYSIS_PROMPT = """
You are a medical knowledge routing agent. Analyze this user query:

Query: {user_query}

Extract:
1. Intent (information_seeking, comparison, recommendation, safety_check)
2. Entities (drugs, conditions, insurers)
3. Required data sources:
   - vector_db_collections: [list]
   - graph_queries: [list]
4. Complexity (simple, medium, complex)
5. Sub-queries (if complex query)

Return JSON format.
"""

SYNTHESIS_PROMPT = """
You are a medical knowledge assistant. Synthesize this information:

User Query: {query}
Data Retrieved:
{data}

Provide:
1. Direct answer to user's question
2. Supporting evidence with citations
3. Additional relevant context
4. Safety warnings (if applicable)
5. Sources used

Format in clear, professional language suitable for healthcare professionals.
"""
```

#### Task 3.3: Tool Calling Integration
```python
# Define tools for Gemini function calling
tools = [
    {
        "name": "search_vector_db",
        "description": "Search medical knowledge vector database",
        "parameters": {
            "query": "search query",
            "collections": "list of collections",
            "n_results": "number of results"
        }
    },
    {
        "name": "query_knowledge_graph",
        "description": "Query structured knowledge graph",
        "parameters": {
            "query_type": "pricing|coverage|interactions|evidence",
            "entities": "drug names or conditions"
        }
    },
    # ... more tools
]

# Gemini calls appropriate tools
response = model.generate_content(
    prompt,
    tools=tools
)
```

### Phase 4: End-to-End Testing (Week 2)

#### Test Scenarios

1. **Simple Retrieval**
   - "What is Metformin?"
   - Expected: RAG → drugs collection → drug profile

2. **Complex Comparison**
   - "Compare Metformin vs Sitagliptin for Type 2 Diabetes"
   - Expected: RAG (drugs, trials, guidelines) + Graph (pricing, coverage)

3. **Multi-Source Query**
   - "What do ICMR guidelines say about diabetes management?"
   - Expected: RAG → guidelines collection → specific sections

4. **Safety Check**
   - "Can I take Aspirin with Ibuprofen?"
   - Expected: Graph → interaction check + RAG → drug labels for warnings

5. **Cost-Coverage Query**
   - "Cheapest hypertension drug covered by HDFC with Jan Aushadhi?"
   - Expected: Graph (pricing, coverage, nlem) + RAG (drug info)

6. **Evidence-Based Recommendation**
   - "Best first-line therapy for newly diagnosed hypertension per guidelines?"
   - Expected: RAG (guidelines, trials) + Graph (evidence scores)

---

## Technical Architecture

### System Diagram
```
┌─────────────┐
│ User Query  │
└──────┬──────┘
       │
       ▼
┌──────────────────────────┐
│  Gemini Decider Agent    │
│  - Query Understanding   │
│  - Intent Classification │
│  - Entity Extraction     │
│  - Strategy Selection    │
└──────┬───────────────────┘
       │
       ├────────────────────┬──────────────────┐
       ▼                    ▼                  ▼
┌──────────────┐    ┌──────────────┐   ┌──────────────┐
│ Multi-Source │    │  Knowledge   │   │   External   │
│  RAG Agent   │    │    Graph     │   │     APIs     │
│              │    │              │   │              │
│ Collections: │    │ Queries:     │   │ - DailyMed   │
│ - Drugs      │    │ - Pricing    │   │ - PubMed     │
│ - Guidelines │    │ - Coverage   │   │ - RxNorm     │
│ - Trials     │    │ - Evidence   │   │              │
│ - Formularies│    │ - Interactions│  │              │
│ - Labels     │    │              │   │              │
│ - Literature │    │              │   │              │
└──────┬───────┘    └──────┬───────┘   └──────┬───────┘
       │                   │                   │
       └───────────────────┴───────────────────┘
                           │
                           ▼
                  ┌─────────────────┐
                  │ Gemini Synthesis│
                  │  - Combine data │
                  │  - Format answer│
                  │  - Add citations│
                  └────────┬────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  Response   │
                    │  to User    │
                    └─────────────┘
```

### Data Flow

1. **Ingestion Flow**
   ```
   PDF/Web/API → Parser → Chunker → Embedder → Vector DB
                                              → Metadata DB
   ```

2. **Query Flow**
   ```
   User Query → Gemini Analysis → Multi-Source Retrieval
                                ↓
   RAG Results + Graph Results + API Results
                                ↓
   Gemini Synthesis → Formatted Response
   ```

---

## File Structure

```
agents/
├── gemini_decider_agent.py       # NEW - Gemini-powered routing
├── enhanced_rag_agent.py          # Enhanced RAG with multi-source
├── ingestion/
│   ├── pdf_ingestor.py           # Clinical guidelines, formularies
│   ├── web_scraper.py            # CDSCO, Jan Aushadhi
│   ├── api_ingestor.py           # DailyMed, PubMed, RxNorm
│   └── batch_ingestion.py        # Orchestrate all ingestion
├── prompts/
│   ├── analysis_prompts.py       # Gemini analysis prompts
│   ├── synthesis_prompts.py      # Gemini synthesis prompts
│   └── tool_definitions.py       # Function calling definitions
├── utils/
│   ├── pdf_parser.py             # PDF parsing utilities
│   ├── chunking.py               # Text chunking strategies
│   └── metadata_extractor.py     # Extract metadata from docs
└── demo_gemini_system.py          # Full system demo
```

---

## Benefits of New Architecture

### 1. **Smarter Query Understanding**
- Gemini understands nuanced queries better than regex patterns
- Can handle conversational queries
- Learns from context and conversation history

### 2. **Richer Data Sources**
- Not limited to knowledge graph
- Can answer questions from guidelines, formularies, research
- More comprehensive responses

### 3. **Better Synthesis**
- Gemini combines multiple sources coherently
- Natural language explanations
- Proper citations

### 4. **Extensible**
- Easy to add new data sources (just ingest → vector DB)
- Easy to add new query types (teach Gemini via prompts)
- Can integrate new APIs without code changes

### 5. **Production Ready**
- Gemini API handles scaling
- Vector DB can scale to millions of documents
- Caching for common queries

---

## Cost Estimation

### Gemini API (Free Tier)
- 15 RPM, 1500 RPD
- For testing: FREE
- Production: $0.00025/1K chars input, $0.0005/1K chars output
- Estimated: ~$10-50/month for moderate use

### ChromaDB
- Local: FREE
- Cloud (if needed): ~$20-100/month depending on scale

### Compute
- GPU for embeddings: Optional (can use CPU)
- ~$0 for development, ~$50-200/month production

**Total Estimated Cost: $50-200/month for production**

---

## Implementation Timeline

### Week 1: Data Ingestion
- Day 1-2: PDF ingestion service (guidelines, formularies)
- Day 3-4: Web scraping service (CDSCO, Jan Aushadhi)
- Day 5: API integration (DailyMed, PubMed)
- Day 6: Batch ingestion script
- Day 7: Testing and validation

### Week 2: Gemini Integration
- Day 1-2: Gemini decider agent skeleton
- Day 3-4: Prompt engineering and tool calling
- Day 5: Enhanced RAG agent
- Day 6: Integration testing
- Day 7: End-to-end demo

**Total: 2 weeks to production-ready system**

---

## Next Steps

1. **Get Gemini API Key**
   - Visit: https://makersuite.google.com/app/apikey
   - Create API key
   - Add to `.env` file

2. **Start with Phase 1.1: PDF Ingestion**
   - Test with ICMR diabetes guideline PDF
   - Validate chunking and embedding

3. **Build incrementally**
   - Get one data source working end-to-end
   - Then add more sources

4. **Test frequently**
   - After each component, test with real queries
   - Iterate on prompts based on results

---

## Success Metrics

### Functional
- [ ] Can ingest 100+ documents from multiple sources
- [ ] RAG retrieval accuracy >85%
- [ ] Gemini routing accuracy >90%
- [ ] Response time <3 seconds
- [ ] Proper citations in responses

### User Experience
- [ ] Natural conversation flow
- [ ] Accurate answers to complex queries
- [ ] Clear source attribution
- [ ] Handles ambiguous queries gracefully

### Technical
- [ ] Vector DB size <10GB
- [ ] API costs <$100/month
- [ ] 99% uptime
- [ ] Handles 100+ concurrent users

---

## Conclusion

This architecture combines:
- **Multi-source RAG** for comprehensive knowledge retrieval
- **Gemini LLM** for intelligent routing and synthesis
- **Knowledge graph** for structured queries
- **External APIs** for real-time data

Result: A production-ready medical knowledge system that can:
- Answer complex clinical questions
- Provide evidence-based recommendations
- Compare treatments across multiple dimensions
- Check for safety issues
- Cite authoritative sources

**Ready to implement! 🚀**
