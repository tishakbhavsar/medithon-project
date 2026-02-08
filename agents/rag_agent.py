"""
RAG Agent - Retrieval Augmented Generation
Builds and queries a vector database from medical knowledge
"""

import json
import chromadb
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
import os
import time

class RAGAgent:
    """
    RAG Agent for semantic search over medical knowledge
    Uses ChromaDB vector database with sentence-transformers embeddings
    """
    
    def __init__(self, persist_directory: str = "./data/vector_db"):
        """
        Initialize RAG agent with vector database
        
        Args:
            persist_directory: Where to store ChromaDB data
        """
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)
        
        # Initialize ChromaDB client (persistent storage)
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # Initialize embedding model (local, no API key needed)
        print("Loading embedding model (this may take a moment)...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        print("✓ Embedding model loaded")
        
        # Get or create collections for different knowledge types
        self.collections = {
            'drugs': self.client.get_or_create_collection(
                name="drugs",
                metadata={"description": "Drug information including mechanisms, indications"}
            ),
            'guidelines': self.client.get_or_create_collection(
                name="guidelines", 
                metadata={"description": "Clinical guidelines and recommendations"}
            ),
            'trials': self.client.get_or_create_collection(
                name="trials",
                metadata={"description": "Clinical trial data and outcomes"}
            ),
            'regulatory': self.client.get_or_create_collection(
                name="regulatory",
                metadata={"description": "Regulatory information, approvals, schedules"}
            )
        }
        
        print(f"✓ Initialized {len(self.collections)} collections")
    
    def build_vector_database_from_kg(self, kg_nodes_path: str, kg_edges_path: str):
        """
        Build vector database from knowledge graph data
        
        Args:
            kg_nodes_path: Path to knowledge graph nodes JSON
            kg_edges_path: Path to knowledge graph edges JSON
        """
        print("\n=== BUILDING VECTOR DATABASE FROM KNOWLEDGE GRAPH ===")
        
        # Load knowledge graph data
        with open(kg_nodes_path, 'r') as f:
            nodes = json.load(f)
        with open(kg_edges_path, 'r') as f:
            edges = json.load(f)
        
        # Process drug nodes
        drug_docs = []
        drug_ids = []
        drug_metadatas = []
        
        for node in nodes:
            if node.get('node_type') == 'Drug' or node.get('type') == 'Drug':
                # Create rich text description for embedding
                doc_text = self._create_drug_document(node)
                drug_docs.append(doc_text)
                drug_ids.append(node['id'])
                
                # Store metadata for filtering
                metadata = {
                    'name': node.get('inn', node.get('id', '')),
                    'class': node.get('therapeutic_class', ''),
                    'nlem': str(node.get('nlem_listed', False)),
                    'type': 'drug'
                }
                drug_metadatas.append(metadata)
        
        if drug_docs:
            print(f"Adding {len(drug_docs)} drugs to vector database...")
            self.collections['drugs'].add(
                documents=drug_docs,
                ids=drug_ids,
                metadatas=drug_metadatas
            )
            print(f"✓ Added {len(drug_docs)} drugs")
        
        # Process clinical guideline nodes
        guideline_docs = []
        guideline_ids = []
        guideline_metadatas = []
        
        for node in nodes:
            if node.get('node_type') == 'ClinicalGuideline' or node.get('type') == 'ClinicalGuideline':
                doc_text = self._create_guideline_document(node)
                guideline_docs.append(doc_text)
                guideline_ids.append(node['id'])
                
                metadata = {
                    'title': node.get('title', node.get('id', '')),
                    'source': node.get('source', ''),
                    'type': 'guideline'
                }
                guideline_metadatas.append(metadata)
        
        if guideline_docs:
            print(f"Adding {len(guideline_docs)} guidelines to vector database...")
            self.collections['guidelines'].add(
                documents=guideline_docs,
                ids=guideline_ids,
                metadatas=guideline_metadatas
            )
            print(f"✓ Added {len(guideline_docs)} guidelines")
        
        # Process clinical trial nodes
        trial_docs = []
        trial_ids = []
        trial_metadatas = []
        
        for node in nodes:
            if node.get('node_type') == 'ClinicalTrial' or node.get('type') == 'ClinicalTrial':
                doc_text = self._create_trial_document(node)
                trial_docs.append(doc_text)
                trial_ids.append(node['id'])
                
                metadata = {
                    'title': node.get('title', node.get('id', '')),
                    'nct_id': node.get('nct_id', ''),
                    'phase': node.get('phase', ''),
                    'type': 'trial'
                }
                trial_metadatas.append(metadata)
        
        if trial_docs:
            print(f"Adding {len(trial_docs)} clinical trials to vector database...")
            self.collections['trials'].add(
                documents=trial_docs,
                ids=trial_ids,
                metadatas=trial_metadatas
            )
            print(f"✓ Added {len(trial_docs)} trials")
        
        # Process regulatory information (from drug nodes)
        regulatory_docs = []
        regulatory_ids = []
        regulatory_metadatas = []
        
        for node in nodes:
            if (node.get('node_type') == 'Drug' or node.get('type') == 'Drug') and node.get('approval_status'):
                doc_text = self._create_regulatory_document(node)
                regulatory_docs.append(doc_text)
                regulatory_ids.append(f"{node['id']}_regulatory")
                
                metadata = {
                    'drug_name': node.get('inn', node.get('id', '')),
                    'approval_status': node.get('approval_status', ''),
                    'type': 'regulatory'
                }
                regulatory_metadatas.append(metadata)
        
        if regulatory_docs:
            print(f"Adding {len(regulatory_docs)} regulatory documents to vector database...")
            self.collections['regulatory'].add(
                documents=regulatory_docs,
                ids=regulatory_ids,
                metadatas=regulatory_metadatas
            )
            print(f"✓ Added {len(regulatory_docs)} regulatory documents")
        
        print("\n=== VECTOR DATABASE BUILD COMPLETE ===")
        print(f"Total documents indexed: {sum([len(drug_docs), len(guideline_docs), len(trial_docs), len(regulatory_docs)])}")
        
        # Allow time for indexing to complete
        print("Waiting for indexing to complete...")
        time.sleep(2)
        print("✓ Indexing complete")
    
    def _create_drug_document(self, node: Dict) -> str:
        """Create rich text document for drug node"""
        doc_parts = [
            f"Drug: {node.get('inn', node.get('id', 'Unknown'))}",
            f"Therapeutic Class: {node.get('therapeutic_class', 'Unknown')}",
            f"International Nonproprietary Name (INN): {node.get('inn', '')}",
            f"RxNorm Concept ID: {node.get('rxcui', '')}",
        ]
        
        if node.get('mechanism_of_action'):
            doc_parts.append(f"Mechanism of Action: {node['mechanism_of_action']}")
        
        if node.get('indications'):
            indications = node['indications'] if isinstance(node['indications'], list) else [node['indications']]
            doc_parts.append(f"Clinical Indications: {', '.join(indications)}")
        
        if node.get('nlem_listed'):
            doc_parts.append("Listed in National List of Essential Medicines (NLEM)")
        
        pricing = []
        if node.get('mrp_inr'):
            pricing.append(f"MRP: Rs.{node['mrp_inr']}")
        if node.get('jan_aushadhi_price'):
            pricing.append(f"Jan Aushadhi: Rs.{node['jan_aushadhi_price']}")
        if pricing:
            doc_parts.append(f"Pricing: {', '.join(pricing)}")
        
        return " | ".join(doc_parts)
    
    def _create_guideline_document(self, node: Dict) -> str:
        """Create rich text document for guideline node"""
        doc_parts = [
            f"Clinical Guideline: {node.get('title', node.get('id', 'Unknown'))}",
            f"Source: {node.get('source', 'Unknown')}",
            f"Year: {node.get('year', 'N/A')}",
        ]
        
        if node.get('condition'):
            doc_parts.append(f"Condition: {node['condition']}")
        
        if node.get('key_recommendations'):
            doc_parts.append(f"Key Recommendations: {node['key_recommendations']}")
        
        if node.get('url'):
            doc_parts.append(f"URL: {node['url']}")
        
        return " | ".join(doc_parts)
    
    def _create_trial_document(self, node: Dict) -> str:
        """Create rich text document for trial node"""
        doc_parts = [
            f"Clinical Trial: {node.get('title', node.get('id', 'Unknown'))}",
            f"NCT ID: {node.get('nct_id', '')}",
            f"Phase: {node.get('phase', 'Unknown')}",
            f"Status: {node.get('status', 'Unknown')}",
        ]
        
        if node.get('conditions'):
            conditions = node['conditions'] if isinstance(node['conditions'], list) else [node['conditions']]
            doc_parts.append(f"Conditions: {', '.join(conditions)}")
        
        if node.get('interventions'):
            interventions = node['interventions'] if isinstance(node['interventions'], list) else [node['interventions']]
            doc_parts.append(f"Interventions: {', '.join(interventions)}")
        
        if node.get('outcomes'):
            doc_parts.append(f"Outcomes: {node['outcomes']}")
        
        if node.get('url'):
            doc_parts.append(f"URL: {node['url']}")
        
        return " | ".join(doc_parts)
    
    def _create_regulatory_document(self, node: Dict) -> str:
        """Create rich text document for regulatory information"""
        doc_parts = [
            f"Regulatory Information for {node.get('inn', node.get('id', 'Unknown'))}",
            f"Approval Status: {node.get('approval_status', 'Unknown')}",
        ]
        
        if node.get('schedule'):
            doc_parts.append(f"Schedule: {node['schedule']}")
        
        if node.get('manufacturer'):
            doc_parts.append(f"Manufacturer: {node['manufacturer']}")
        
        if node.get('approval_date'):
            doc_parts.append(f"Approval Date: {node['approval_date']}")
        
        return " | ".join(doc_parts)
    
    def semantic_search(self, query: str, collection_name: str = 'drugs', 
                       n_results: int = 5) -> List[Dict]:
        """
        Perform semantic search over specified collection
        
        Args:
            query: Natural language query
            collection_name: Which collection to search ('drugs', 'guidelines', 'trials', 'regulatory')
            n_results: Number of results to return
            
        Returns:
            List of search results with documents, metadata, and distances
        """
        if collection_name not in self.collections:
            return []
        
        collection = self.collections[collection_name]
        
        # Query the collection
        results = collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        # Format results
        formatted_results = []
        if results['ids'] and results['ids'][0]:
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    'id': results['ids'][0][i],
                    'document': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                    'distance': results['distances'][0][i] if results['distances'] else 0.0
                })
        
        return formatted_results
    
    def search_all_collections(self, query: str, n_results_per_collection: int = 3) -> Dict[str, List[Dict]]:
        """
        Search across all collections
        
        Args:
            query: Natural language query
            n_results_per_collection: Number of results from each collection
            
        Returns:
            Dictionary with results from each collection
        """
        all_results = {}
        
        for collection_name in self.collections.keys():
            results = self.semantic_search(query, collection_name, n_results_per_collection)
            if results:
                all_results[collection_name] = results
        
        return all_results
    
    def get_database_stats(self) -> Dict:
        """Get statistics about the vector database"""
        stats = {}
        for name, collection in self.collections.items():
            stats[name] = collection.count()
        
        stats['total_documents'] = sum(stats.values())
        return stats


if __name__ == "__main__":
    # Initialize RAG agent
    rag = RAGAgent()
    
    # Build vector database from knowledge graph
    kg_nodes_path = "data/knowledge_graph_nodes.json"
    kg_edges_path = "data/knowledge_graph_edges.json"
    
    if os.path.exists(kg_nodes_path) and os.path.exists(kg_edges_path):
        rag.build_vector_database_from_kg(kg_nodes_path, kg_edges_path)
        
        # Display database stats
        print("\n=== VECTOR DATABASE STATISTICS ===")
        stats = rag.get_database_stats()
        for collection, count in stats.items():
            if collection != 'total_documents':
                print(f"  {collection.capitalize()}: {count} documents")
        print(f"  TOTAL: {stats['total_documents']} documents")
        
        # Test semantic search
        print("\n=== TEST SEMANTIC SEARCHES ===")
        
        print("\n1. Search for diabetes treatment:")
        results = rag.semantic_search("best medications for type 2 diabetes blood sugar control", 'drugs', 3)
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result['metadata'].get('name', 'Unknown')} (distance: {result['distance']:.3f})")
            print(f"     {result['document'][:150]}...")
        
        print("\n2. Search for cardiovascular guidelines:")
        results = rag.semantic_search("heart disease blood pressure treatment guidelines", 'guidelines', 2)
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result['metadata'].get('title', 'Unknown')} (distance: {result['distance']:.3f})")
        
        print("\n3. Search for hypertension trials:")
        results = rag.semantic_search("clinical trials for high blood pressure medications", 'trials', 2)
        for i, result in enumerate(results, 1):
            print(f"  {i}. {result['metadata'].get('title', 'Unknown')} (distance: {result['distance']:.3f})")
        
        print("\n4. Search all collections for 'pain relief':")
        all_results = rag.search_all_collections("pain relief anti-inflammatory medications", 2)
        for collection, results in all_results.items():
            print(f"\n  {collection.upper()}:")
            for result in results:
                name = result['metadata'].get('name') or result['metadata'].get('title', 'Unknown')
                print(f"    - {name} (distance: {result['distance']:.3f})")
        
        print("\n✓ RAG Agent fully operational!")
    else:
        print(f"ERROR: Knowledge graph files not found at {kg_nodes_path}")
        print("Please run build_knowledge_graph_inmemory.py first")
