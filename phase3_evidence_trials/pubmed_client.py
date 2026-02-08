"""
PubMed Entrez API Client

API Documentation: https://www.ncbi.nlm.nih.gov/books/NBK25501/

MANDATORY RULES:
- Focus on meta-analyses and RCTs ONLY
- Extract ONLY factual data (PMIDs, study design, outcomes)
- NO interpretations or conclusions
- Full PMID provenance
- Handle API rate limiting (3 requests/second without API key)

Example query:
  https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=metoprolol+AND+randomized+controlled+trial
"""

import requests
import time
import xml.etree.ElementTree as ET
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ontology.entities import EvidenceStatement


@dataclass
class PubMedArticle:
    """PubMed article metadata"""
    pmid: str
    title: str
    abstract: Optional[str]
    publication_types: List[str]  # e.g., ["Randomized Controlled Trial", "Meta-Analysis"]
    authors: List[str]
    journal: Optional[str]
    pub_date: Optional[str]
    mesh_terms: List[str]  # Medical Subject Headings


class PubMedClient:
    """
    Client for PubMed Entrez API.
    
    Features:
    - Search for meta-analyses and RCTs by drug
    - Filter by publication type
    - Extract article metadata
    - Rate limiting compliance
    
    Usage:
        client = PubMedClient()
        articles = client.search_rcts("metoprolol", "hypertension")
        meta_analyses = client.search_meta_analyses("metoprolol")
    """
    
    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    
    def __init__(self, api_key: Optional[str] = None, rate_limit_delay: float = 0.34):
        """
        Initialize client with optional API key.
        
        Args:
            api_key: NCBI API key for higher rate limits (10 req/sec vs 3 req/sec)
            rate_limit_delay: Seconds between requests (0.34 = ~3/sec without key)
        """
        self.api_key = api_key
        self.rate_limit_delay = rate_limit_delay if not api_key else 0.1
        self.last_request_time = 0.0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'MediThon26-Evidence-Trials/1.0'
        })
    
    def _rate_limit(self):
        """Enforce rate limiting between requests"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - time_since_last)
        
        self.last_request_time = time.time()
    
    def _build_params(self, **kwargs) -> Dict[str, str]:
        """Build API parameters with optional API key"""
        params = kwargs.copy()
        if self.api_key:
            params['api_key'] = self.api_key
        return params
    
    def search_rcts(self, drug_name: str, condition: Optional[str] = None, 
                    max_results: int = 50) -> List[str]:
        """
        Search for Randomized Controlled Trials involving a drug.
        
        Args:
            drug_name: Drug name to search for
            condition: Optional condition filter (e.g., "hypertension")
            max_results: Maximum PMIDs to return
            
        Returns:
            List of PMIDs
        """
        # Build search query
        query_parts = [
            f"{drug_name}[Title/Abstract]",
            '"Randomized Controlled Trial"[Publication Type]'
        ]
        
        if condition:
            query_parts.append(f"{condition}[Title/Abstract]")
        
        query = " AND ".join(query_parts)
        
        return self._search(query, max_results)
    
    def search_meta_analyses(self, drug_name: str, condition: Optional[str] = None,
                            max_results: int = 50) -> List[str]:
        """
        Search for meta-analyses involving a drug.
        
        Args:
            drug_name: Drug name to search for
            condition: Optional condition filter
            max_results: Maximum PMIDs to return
            
        Returns:
            List of PMIDs
        """
        query_parts = [
            f"{drug_name}[Title/Abstract]",
            '"Meta-Analysis"[Publication Type]'
        ]
        
        if condition:
            query_parts.append(f"{condition}[Title/Abstract]")
        
        query = " AND ".join(query_parts)
        
        return self._search(query, max_results)
    
    def _search(self, query: str, max_results: int) -> List[str]:
        """
        Execute PubMed search.
        
        Args:
            query: PubMed search query
            max_results: Maximum results to return
            
        Returns:
            List of PMIDs
        """
        self._rate_limit()
        
        url = f"{self.BASE_URL}/esearch.fcgi"
        params = self._build_params(
            db='pubmed',
            term=query,
            retmax=min(max_results, 500),  # API max is typically 500
            retmode='json'
        )
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            pmids = data.get('esearchresult', {}).get('idlist', [])
            
            return pmids
            
        except Exception as e:
            print(f"Error searching PubMed: {e}")
            return []
    
    def fetch_article_details(self, pmid: str) -> Optional[PubMedArticle]:
        """
        Fetch detailed metadata for a PubMed article.
        
        Args:
            pmid: PubMed ID
            
        Returns:
            PubMedArticle with metadata, or None if not found
        """
        self._rate_limit()
        
        url = f"{self.BASE_URL}/efetch.fcgi"
        params = self._build_params(
            db='pubmed',
            id=pmid,
            retmode='xml'
        )
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # Parse XML
            root = ET.fromstring(response.content)
            article = root.find('.//PubmedArticle')
            
            if article is None:
                return None
            
            # Extract metadata
            medline = article.find('MedlineCitation')
            if medline is None:
                return None
            
            article_elem = medline.find('Article')
            if article_elem is None:
                return None
            
            # Title
            title_elem = article_elem.find('ArticleTitle')
            title = title_elem.text if title_elem is not None else "No title"
            
            # Abstract
            abstract_elem = article_elem.find('.//AbstractText')
            abstract = abstract_elem.text if abstract_elem is not None else None
            
            # Publication types
            pub_types = []
            for pt in article_elem.findall('.//PublicationType'):
                if pt.text:
                    pub_types.append(pt.text)
            
            # Authors
            authors = []
            for author in article_elem.findall('.//Author'):
                lastname = author.find('LastName')
                forename = author.find('ForeName')
                if lastname is not None:
                    name = lastname.text
                    if forename is not None:
                        name = f"{forename.text} {name}"
                    authors.append(name)
            
            # Journal
            journal_elem = article_elem.find('.//Journal/Title')
            journal = journal_elem.text if journal_elem is not None else None
            
            # Publication date
            pub_date_elem = article_elem.find('.//PubDate')
            pub_date = None
            if pub_date_elem is not None:
                year = pub_date_elem.find('Year')
                month = pub_date_elem.find('Month')
                if year is not None:
                    pub_date = year.text
                    if month is not None:
                        pub_date = f"{year.text}-{month.text}"
            
            # MeSH terms
            mesh_terms = []
            for mesh in medline.findall('.//MeshHeading/DescriptorName'):
                if mesh.text:
                    mesh_terms.append(mesh.text)
            
            return PubMedArticle(
                pmid=pmid,
                title=title,
                abstract=abstract,
                publication_types=pub_types,
                authors=authors[:5],  # Limit to first 5 authors
                journal=journal,
                pub_date=pub_date,
                mesh_terms=mesh_terms
            )
            
        except (requests.exceptions.RequestException, ET.ParseError) as e:
            print(f"Error fetching article {pmid}: {e}")
            return None
    
    def create_evidence_statement(self, pmid: str, drug_rxcui: str, 
                                  source_type: str = "rct") -> Optional[EvidenceStatement]:
        """
        Create an EvidenceStatement from a PubMed article.
        
        IMPORTANT: NO interpretations, ONLY factual metadata.
        
        Args:
            pmid: PubMed ID
            drug_rxcui: RxCUI of drug being studied
            source_type: "rct" or "meta_analysis"
            
        Returns:
            EvidenceStatement entity
        """
        article = self.fetch_article_details(pmid)
        
        if not article:
            return None
        
        # Validate publication type matches source_type
        if source_type == "meta_analysis":
            if "Meta-Analysis" not in article.publication_types:
                print(f"Warning: PMID {pmid} is not a meta-analysis")
                return None
        elif source_type == "rct":
            if "Randomized Controlled Trial" not in article.publication_types:
                print(f"Warning: PMID {pmid} is not an RCT")
                return None
        
        # Create factual description (NO conclusions)
        pub_types_str = ", ".join(article.publication_types[:3])
        description = f"{article.title[:100]}... ({pub_types_str})"
        
        statement = EvidenceStatement(
            statement_id=EvidenceStatement.generate_id(
                drug_rxcui, "studied_in", pmid, "PubMed"
            ),
            subject_id=drug_rxcui,
            predicate="studied_in",
            object_id=pmid,
            source="PubMed",
            source_type=source_type,
            source_id=pmid,
            description=description,
            evidence_level="high" if "Randomized Controlled Trial" in article.publication_types else "medium",
            metadata={
                'title': article.title,
                'authors': article.authors,
                'journal': article.journal,
                'pub_date': article.pub_date,
                'abstract': article.abstract[:500] if article.abstract else None  # Truncate
            }
        )
        
        return statement


# ==================== Convenience Functions ====================

def find_rct_evidence(drug_name: str, drug_rxcui: str, max_results: int = 10) -> List[EvidenceStatement]:
    """
    Find RCT evidence for a drug.
    
    Args:
        drug_name: Drug name for search
        drug_rxcui: RxCUI for entity linking
        max_results: Maximum statements to return
        
    Returns:
        List of EvidenceStatement entities
    """
    client = PubMedClient()
    
    # Search for RCTs
    pmids = client.search_rcts(drug_name, max_results=max_results)
    
    # Create evidence statements
    statements = []
    for pmid in pmids:
        statement = client.create_evidence_statement(pmid, drug_rxcui, source_type="rct")
        if statement:
            statements.append(statement)
    
    return statements


def find_meta_analysis_evidence(drug_name: str, drug_rxcui: str, max_results: int = 5) -> List[EvidenceStatement]:
    """
    Find meta-analysis evidence for a drug.
    
    Args:
        drug_name: Drug name for search
        drug_rxcui: RxCUI for entity linking
        max_results: Maximum statements to return
        
    Returns:
        List of EvidenceStatement entities
    """
    client = PubMedClient()
    
    # Search for meta-analyses
    pmids = client.search_meta_analyses(drug_name, max_results=max_results)
    
    # Create evidence statements
    statements = []
    for pmid in pmids:
        statement = client.create_evidence_statement(pmid, drug_rxcui, source_type="meta_analysis")
        if statement:
            statements.append(statement)
    
    return statements
