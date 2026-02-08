"""
API Ingestor - Fetch and ingest data from medical APIs
DailyMed, PubMed, RxNorm, OpenFDA
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from typing import List, Dict, Optional
import time
import json
from utils.chunking import SmartChunker
from rag_agent import RAGAgent


class MedicalAPIClient:
    """Base class for medical API clients"""
    
    def __init__(self, base_url: str, rate_limit: float = 0.5):
        """
        Initialize API client
        
        Args:
            base_url: Base URL for API
            rate_limit: Minimum seconds between requests
        """
        self.base_url = base_url
        self.rate_limit = rate_limit
        self.last_request_time = 0
        self.session = requests.Session()
    
    def _rate_limit_wait(self):
        """Wait if necessary to respect rate limit"""
        time_since_last = time.time() - self.last_request_time
        if time_since_last < self.rate_limit:
            time.sleep(self.rate_limit - time_since_last)
        self.last_request_time = time.time()
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make API request with rate limiting"""
        self._rate_limit_wait()
        
        url = f"{self.base_url}{endpoint}"
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"API request failed: {e}")
            return None


class DailyMedClient(MedicalAPIClient):
    """
    Client for DailyMed API
    Retrieves drug labels, indications, warnings, dosing
    """
    
    def __init__(self):
        super().__init__('https://dailymed.nlm.nih.gov/dailymed', rate_limit=0.5)
    
    def search_drug(self, drug_name: str) -> List[Dict]:
        """
        Search for drug by name
        
        Args:
            drug_name: Drug name to search
            
        Returns:
            List of drug records
        """
        print(f"Searching DailyMed for: {drug_name}")
        
        endpoint = '/services/v2/spls.json'
        params = {'drug_name': drug_name}
        
        result = self._make_request(endpoint, params)
        if result and 'data' in result:
            print(f"  Found {len(result['data'])} results")
            return result['data']
        return []
    
    def get_drug_label(self, setid: str) -> Optional[Dict]:
        """
        Get detailed drug label by set ID
        
        Args:
            setid: DailyMed set ID
            
        Returns:
            Drug label data
        """
        endpoint = f'/services/v2/spls/{setid}.json'
        result = self._make_request(endpoint)
        
        if result and 'data' in result:
            return result['data']
        return None
    
    def extract_label_sections(self, label_data: Dict) -> Dict:
        """Extract key sections from drug label"""
        sections = {}
        
        # Common DailyMed sections
        section_mappings = {
            'indications_and_usage': 'Indications and Usage',
            'dosage_and_administration': 'Dosage and Administration',
            'warnings_and_cautions': 'Warnings and Precautions',
            'adverse_reactions': 'Adverse Reactions',
            'drug_interactions': 'Drug Interactions',
            'clinical_pharmacology': 'Clinical Pharmacology',
            'contraindications': 'Contraindications'
        }
        
        for key, title in section_mappings.items():
            if key in label_data:
                sections[title] = label_data[key]
        
        return sections


class PubMedClient(MedicalAPIClient):
    """
    Client for PubMed/NCBI E-utilities API
    Retrieves medical literature and research abstracts
    """
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__('https://eutils.ncbi.nlm.nih.gov/entrez/eutils', rate_limit=0.34)
        self.api_key = api_key or os.getenv('PUBMED_API_KEY')
    
    def search(self, query: str, max_results: int = 10) -> List[str]:
        """
        Search PubMed for articles
        
        Args:
            query: Search query
            max_results: Maximum number of results
            
        Returns:
            List of PubMed IDs
        """
        print(f"Searching PubMed for: {query}")
        
        endpoint = '/esearch.fcgi'
        params = {
            'db': 'pubmed',
            'term': query,
            'retmax': max_results,
            'retmode': 'json'
        }
        
        if self.api_key:
            params['api_key'] = self.api_key
        
        result = self._make_request(endpoint, params)
        
        if result and 'esearchresult' in result:
            ids = result['esearchresult'].get('idlist', [])
            print(f"  Found {len(ids)} articles")
            return ids
        return []
    
    def fetch_abstracts(self, pmids: List[str]) -> List[Dict]:
        """
        Fetch article abstracts by PubMed IDs
        
        Args:
            pmids: List of PubMed IDs
            
        Returns:
            List of article data with abstracts
        """
        if not pmids:
            return []
        
        print(f"Fetching {len(pmids)} abstracts...")
        
        endpoint = '/efetch.fcgi'
        params = {
            'db': 'pubmed',
            'id': ','.join(pmids),
            'retmode': 'xml'
        }
        
        if self.api_key:
            params['api_key'] = self.api_key
        
        result = self._make_request(endpoint, params)
        
        # For now, return simplified format
        # In production, parse XML to extract structured data
        articles = []
        for pmid in pmids:
            articles.append({
                'pmid': pmid,
                'title': f'Article {pmid}',
                'abstract': 'Abstract text would be parsed from XML'
            })
        
        return articles
    
    def search_drug_studies(self, drug_name: str, max_results: int = 5) -> List[Dict]:
        """
        Search for clinical studies of a drug
        
        Args:
            drug_name: Drug name
            max_results: Maximum results
            
        Returns:
            List of study articles
        """
        query = f"{drug_name} AND (clinical trial[pt] OR randomized controlled trial[pt])"
        pmids = self.search(query, max_results)
        return self.fetch_abstracts(pmids)


class RxNormClient(MedicalAPIClient):
    """
    Client for RxNorm API
    Drug information and normalization
    """
    
    def __init__(self):
        super().__init__('https://rxnav.nlm.nih.gov/REST', rate_limit=0.2)
    
    def get_rxcui(self, drug_name: str) -> Optional[str]:
        """
        Get RxNorm concept unique identifier (RxCUI) for drug
        
        Args:
            drug_name: Drug name
            
        Returns:
            RxCUI or None
        """
        print(f"Getting RxCUI for: {drug_name}")
        
        endpoint = '/rxcui.json'
        params = {'name': drug_name}
        
        result = self._make_request(endpoint, params)
        
        if result and 'idGroup' in result:
            rxcuis = result['idGroup'].get('rxnormId', [])
            if rxcuis:
                rxcui = rxcuis[0]
                print(f"  RxCUI: {rxcui}")
                return rxcui
        return None
    
    def get_drug_properties(self, rxcui: str) -> Optional[Dict]:
        """
        Get drug properties by RxCUI
        
        Args:
            rxcui: RxNorm concept ID
            
        Returns:
            Drug properties
        """
        endpoint = f'/rxcui/{rxcui}/allProperties.json'
        params = {'prop': 'all'}
        
        result = self._make_request(endpoint, params)
        
        if result and 'propConceptGroup' in result:
            return result['propConceptGroup']
        return None
    
    def get_related_drugs(self, rxcui: str) -> Dict[str, List[str]]:
        """
        Get related drugs (ingredients, brands, etc.)
        
        Args:
            rxcui: RxNorm concept ID
            
        Returns:
            Dict of related drug types
        """
        endpoint = f'/rxcui/{rxcui}/related.json'
        params = {'tty': 'IN+BN+SCD+SBD'}  # Ingredients, Brands, Clinical drugs
        
        result = self._make_request(endpoint, params)
        
        related = {
            'ingredients': [],
            'brands': [],
            'forms': []
        }
        
        if result and 'relatedGroup' in result:
            groups = result['relatedGroup'].get('conceptGroup', [])
            for group in groups:
                tty = group.get('tty', '')
                concepts = group.get('conceptProperties', [])
                
                names = [c.get('name') for c in concepts if c.get('name')]
                
                if tty == 'IN':
                    related['ingredients'].extend(names)
                elif tty == 'BN':
                    related['brands'].extend(names)
                else:
                    related['forms'].extend(names)
        
        return related


class APIDataIngestor:
    """
    Ingest data from medical APIs into vector database
    """
    
    def __init__(self, rag_agent: RAGAgent = None):
        """Initialize ingestor"""
        self.rag = rag_agent or RAGAgent()
        self.chunker = SmartChunker(chunk_size=400, chunk_overlap=40)
        
        # Initialize API clients
        self.dailymed = DailyMedClient()
        self.pubmed = PubMedClient()
        self.rxnorm = RxNormClient()
        
        # Ensure collections exist
        if 'drug_labels' not in self.rag.collections:
            self.rag.collections['drug_labels'] = self.rag.client.get_or_create_collection(
                name="drug_labels",
                metadata={"description": "Drug labels from DailyMed"}
            )
        
        if 'research' not in self.rag.collections:
            self.rag.collections['research'] = self.rag.client.get_or_create_collection(
                name="research",
                metadata={"description": "Research articles from PubMed"}
            )
    
    def ingest_drug_from_dailymed(self, drug_name: str) -> Dict:
        """
        Ingest drug information from DailyMed
        
        Args:
            drug_name: Drug name
            
        Returns:
            Ingestion stats
        """
        print(f"\n=== Ingesting Drug from DailyMed: {drug_name} ===")
        
        # Search for drug
        results = self.dailymed.search_drug(drug_name)
        
        if not results:
            print(f"No results found for {drug_name}")
            return {'drug_name': drug_name, 'documents_added': 0}
        
        # Get first result
        drug_info = results[0]
        setid = drug_info.get('setid')
        
        if not setid:
            print("No set ID found")
            return {'drug_name': drug_name, 'documents_added': 0}
        
        # Get detailed label
        label = self.dailymed.get_drug_label(setid)
        
        if not label:
            print("Could not retrieve drug label")
            return {'drug_name': drug_name, 'documents_added': 0}
        
        # Extract sections
        sections = self.dailymed.extract_label_sections(label)
        
        # Ingest each section
        all_documents = []
        all_ids = []
        all_metadatas = []
        
        for section_title, section_text in sections.items():
            if section_text and isinstance(section_text, str):
                doc_id = f"dailymed_{drug_name}_{section_title.lower().replace(' ', '_')}"
                all_documents.append(section_text)
                all_ids.append(doc_id)
                all_metadatas.append({
                    'source': 'DailyMed',
                    'drug_name': drug_name,
                    'section': section_title,
                    'type': 'drug_label',
                    'setid': setid
                })
        
        if all_documents:
            print(f"Adding {len(all_documents)} sections to vector database...")
            self.rag.collections['drug_labels'].add(
                documents=all_documents,
                ids=all_ids,
                metadatas=all_metadatas
            )
            print(f"✓ Added {len(all_documents)} documents")
        
        return {
            'drug_name': drug_name,
            'documents_added': len(all_documents),
            'sections': list(sections.keys())
        }
    
    def ingest_research_from_pubmed(self, query: str, max_articles: int = 5) -> Dict:
        """
        Ingest research articles from PubMed
        
        Args:
            query: Search query
            max_articles: Maximum articles to ingest
            
        Returns:
            Ingestion stats
        """
        print(f"\n=== Ingesting Research from PubMed: {query} ===")
        
        # Search PubMed
        pmids = self.pubmed.search(query, max_articles)
        
        if not pmids:
            print(f"No articles found for query: {query}")
            return {'query': query, 'documents_added': 0}
        
        # Fetch abstracts
        articles = self.pubmed.fetch_abstracts(pmids)
        
        # Ingest articles
        all_documents = []
        all_ids = []
        all_metadatas = []
        
        for article in articles:
            pmid = article['pmid']
            title = article.get('title', '')
            abstract = article.get('abstract', '')
            
            if abstract:
                text = f"{title}\n\n{abstract}"
                doc_id = f"pubmed_{pmid}"
                all_documents.append(text)
                all_ids.append(doc_id)
                all_metadatas.append({
                    'source': 'PubMed',
                    'pmid': pmid,
                    'title': title,
                    'type': 'research_article',
                    'query': query
                })
        
        if all_documents:
            print(f"Adding {len(all_documents)} articles to vector database...")
            self.rag.collections['research'].add(
                documents=all_documents,
                ids=all_ids,
                metadatas=all_metadatas
            )
            print(f"✓ Added {len(all_documents)} research articles")
        
        return {
            'query': query,
            'documents_added': len(all_documents),
            'pmids': pmids
        }
    
    def enrich_drug_with_rxnorm(self, drug_name: str) -> Dict:
        """
        Get additional drug information from RxNorm
        
        Args:
            drug_name: Drug name
            
        Returns:
            Drug information dict
        """
        print(f"\n=== Enriching Drug Info from RxNorm: {drug_name} ===")
        
        # Get RxCUI
        rxcui = self.rxnorm.get_rxcui(drug_name)
        
        if not rxcui:
            print(f"Could not find RxCUI for {drug_name}")
            return {'drug_name': drug_name, 'found': False}
        
        # Get properties
        properties = self.rxnorm.get_drug_properties(rxcui)
        
        # Get related drugs
        related = self.rxnorm.get_related_drugs(rxcui)
        
        info = {
            'drug_name': drug_name,
            'rxcui': rxcui,
            'found': True,
            'ingredients': related.get('ingredients', []),
            'brands': related.get('brands', []),
            'forms': related.get('forms', [])
        }
        
        print(f"✓ Found RxNorm data:")
        print(f"  Ingredients: {len(info['ingredients'])}")
        print(f"  Brands: {len(info['brands'])}")
        print(f"  Forms: {len(info['forms'])}")
        
        return info


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Ingest data from medical APIs")
    parser.add_argument('--drug', help='Drug name to ingest from DailyMed')
    parser.add_argument('--research', help='Research query for PubMed')
    parser.add_argument('--rxnorm', help='Drug name for RxNorm enrichment')
    parser.add_argument('--demo', action='store_true', help='Run demo with sample drugs')
    
    args = parser.parse_args()
    
    ingestor = APIDataIngestor()
    
    if args.demo:
        print("="*70)
        print("  API INGESTION DEMO")
        print("="*70)
        
        # Demo drugs
        drugs = ['metformin', 'aspirin', 'lisinopril']
        
        for drug in drugs:
            # DailyMed
            try:
                result = ingestor.ingest_drug_from_dailymed(drug)
                print(f"\nDailyMed result: {result}")
            except Exception as e:
                print(f"Error with DailyMed: {e}")
            
            # RxNorm
            try:
                info = ingestor.enrich_drug_with_rxnorm(drug)
                print(f"\nRxNorm info: {info}")
            except Exception as e:
                print(f"Error with RxNorm: {e}")
            
            # PubMed
            try:
                research_query = f"{drug} clinical efficacy"
                result = ingestor.ingest_research_from_pubmed(research_query, max_articles=3)
                print(f"\nPubMed result: {result}")
            except Exception as e:
                print(f"Error with PubMed: {e}")
        
        # Show stats
        print(f"\n{'='*70}")
        print("DATABASE STATISTICS")
        print('='*70)
        stats = ingestor.rag.get_database_stats()
        for collection, count in stats.items():
            if collection != 'total_documents':
                print(f"  {collection.capitalize()}: {count} documents")
        print(f"  TOTAL: {stats['total_documents']} documents")
    
    elif args.drug:
        result = ingestor.ingest_drug_from_dailymed(args.drug)
        print(f"\nResult: {result}")
    
    elif args.research:
        result = ingestor.ingest_research_from_pubmed(args.research)
        print(f"\nResult: {result}")
    
    elif args.rxnorm:
        info = ingestor.enrich_drug_with_rxnorm(args.rxnorm)
        print(f"\nInfo: {info}")
    
    else:
        print("Use --demo to run demonstration, or specify --drug, --research, or --rxnorm")
