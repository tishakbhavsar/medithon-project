"""
PubMed Client — Literature Fallback Source
===========================================

Fetches mechanism of action from PubMed abstracts.
Used ONLY when openFDA + DailyMed both fail or have low confidence.

API: https://www.ncbi.nlm.nih.gov/books/NBK25501/
"""

import requests
import time
import xml.etree.ElementTree as ET
from typing import Optional, List, Dict, Any
from dataclasses import dataclass


@dataclass
class PubMedAbstract:
    """
    Structured representation of a PubMed abstract.
    
    Contains metadata + abstract text for MOA extraction.
    """
    pmid: str  # PubMed ID
    title: str
    abstract: Optional[str] = None
    
    # Metadata
    authors: Optional[List[str]] = None
    journal: Optional[str] = None
    pub_year: Optional[str] = None
    doi: Optional[str] = None
    
    # Relevance scoring (for filtering)
    relevance_score: float = 0.0
    
    def has_abstract(self) -> bool:
        """Check if abstract text is available."""
        return bool(self.abstract)
    
    def is_review(self) -> bool:
        """Check if this is a review article (higher quality for MOA)."""
        if not self.title:
            return False
        review_keywords = ["review", "overview", "mechanism of action"]
        title_lower = self.title.lower()
        return any(kw in title_lower for kw in review_keywords)


class PubMedClient:
    """
    Client for NCBI Entrez E-utilities API.
    
    Handles:
    - MOA-focused literature search
    - Abstract retrieval
    - Rate limiting (3 requests/second without API key)
    - Retry logic
    """
    
    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    ESEARCH_URL = f"{BASE_URL}/esearch.fcgi"
    EFETCH_URL = f"{BASE_URL}/efetch.fcgi"
    
    RATE_LIMIT_PER_SECOND = 3  # NCBI public limit
    
    def __init__(self, api_key: Optional[str] = None, email: Optional[str] = None, timeout: int = 30):
        """
        Initialize PubMed client.
        
        Args:
            api_key: NCBI API key (optional, increases rate limit to 10/sec)
            email: Contact email (required by NCBI terms of service)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.email = email
        self.timeout = timeout
        self.session = requests.Session()
        
        # Rate limiting state
        self._last_request_time = 0.0
    
    def _enforce_rate_limit(self):
        """Enforce rate limit (3/sec or 10/sec with API key)."""
        rate = 10 if self.api_key else self.RATE_LIMIT_PER_SECOND
        min_interval = 1.0 / rate
        
        elapsed = time.time() - self._last_request_time
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        
        self._last_request_time = time.time()
    
    def _make_request(
        self,
        url: str,
        params: Dict[str, Any],
        max_retries: int = 3
    ) -> Optional[str]:
        """
        Make API request with retry logic.
        
        Args:
            url: API endpoint URL
            params: Query parameters
            max_retries: Number of retry attempts
            
        Returns:
            Response text or None on failure
        """
        # Add standard params
        if self.api_key:
            params["api_key"] = self.api_key
        if self.email:
            params["email"] = self.email
        
        for attempt in range(max_retries):
            try:
                self._enforce_rate_limit()
                
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    return response.text
                
                elif response.status_code == 429:
                    wait_time = (2 ** attempt) * 5
                    print(f"Rate limited (429), waiting {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                
                else:
                    print(f"PubMed API error {response.status_code}")
                    return None
                    
            except requests.exceptions.Timeout:
                print(f"Request timeout (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    
            except requests.exceptions.RequestException as e:
                print(f"Request error: {e}")
                return None
        
        return None
    
    def search_moa(self, inn_name: str, max_results: int = 10) -> List[PubMedAbstract]:
        """
        PRIMARY METHOD: Search PubMed for MOA literature.
        
        Query strategy:
        - Focus on reviews and MOA-specific articles
        - Limit to recent publications (last 10 years)
        
        Args:
            inn_name: INN/generic drug name (e.g., "metoprolol")
            max_results: Maximum number of abstracts to retrieve
            
        Returns:
            List of PubMedAbstract objects
        """
        # Step 1: Search for PMIDs
        pmids = self._search_pmids(inn_name, max_results)
        
        if not pmids:
            return []
        
        # Step 2: Fetch abstracts
        abstracts = self._fetch_abstracts(pmids)
        
        return abstracts
    
    def _search_pmids(self, inn_name: str, max_results: int) -> List[str]:
        """
        Search PubMed for PMIDs.
        
        Query focuses on:
        - "mechanism of action" OR "pharmacology"
        - Review articles (higher quality)
        - Recent publications
        
        Args:
            inn_name: Drug name
            max_results: Maximum results
            
        Returns:
            List of PMIDs
        """
        # Construct search query
        query = f'({inn_name}) AND ("mechanism of action"[Title/Abstract] OR "pharmacology"[Title/Abstract])'
        
        params = {
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "retmode": "xml",
            "sort": "relevance",
            "datetype": "pdat",
            "reldate": 3650  # Last 10 years
        }
        
        response = self._make_request(self.ESEARCH_URL, params)
        
        if not response:
            return []
        
        # Parse XML response
        try:
            root = ET.fromstring(response)
            pmids = [id_elem.text for id_elem in root.findall(".//Id") if id_elem.text]
            return pmids
            
        except ET.ParseError as e:
            print(f"XML parse error: {e}")
            return []
    
    def _fetch_abstracts(self, pmids: List[str]) -> List[PubMedAbstract]:
        """
        Fetch full abstracts for list of PMIDs.
        
        Args:
            pmids: List of PubMed IDs
            
        Returns:
            List of PubMedAbstract objects
        """
        if not pmids:
            return []
        
        # Fetch in batches (NCBI recommends batches of 200)
        batch_size = 200
        all_abstracts = []
        
        for i in range(0, len(pmids), batch_size):
            batch = pmids[i:i + batch_size]
            abstracts = self._fetch_abstract_batch(batch)
            all_abstracts.extend(abstracts)
        
        return all_abstracts
    
    def _fetch_abstract_batch(self, pmids: List[str]) -> List[PubMedAbstract]:
        """
        Fetch batch of abstracts.
        
        Args:
            pmids: List of PMIDs
            
        Returns:
            List of PubMedAbstract objects
        """
        params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml"
        }
        
        response = self._make_request(self.EFETCH_URL, params)
        
        if not response:
            return []
        
        # Parse XML response
        try:
            root = ET.fromstring(response)
            abstracts = []
            
            for article in root.findall(".//PubmedArticle"):
                abstract = self._parse_article(article)
                if abstract:
                    abstracts.append(abstract)
            
            return abstracts
            
        except ET.ParseError as e:
            print(f"XML parse error: {e}")
            return []
    
    def _parse_article(self, article_elem: ET.Element) -> Optional[PubMedAbstract]:
        """
        Parse PubMed article XML into PubMedAbstract.
        
        Args:
            article_elem: XML element for article
            
        Returns:
            PubMedAbstract object or None
        """
        try:
            # Extract PMID
            pmid_elem = article_elem.find(".//PMID")
            if pmid_elem is None or not pmid_elem.text:
                return None
            pmid = pmid_elem.text
            
            # Extract title
            title_elem = article_elem.find(".//ArticleTitle")
            title = title_elem.text if title_elem is not None else "No title"
            
            # Extract abstract
            abstract_elem = article_elem.find(".//AbstractText")
            abstract = abstract_elem.text if abstract_elem is not None else None
            
            # Extract metadata
            journal_elem = article_elem.find(".//Journal/Title")
            journal = journal_elem.text if journal_elem is not None else None
            
            pub_year_elem = article_elem.find(".//PubDate/Year")
            pub_year = pub_year_elem.text if pub_year_elem is not None else None
            
            # Extract authors
            authors = []
            for author in article_elem.findall(".//Author"):
                last_name = author.find("LastName")
                first_name = author.find("ForeName")
                if last_name is not None:
                    author_name = last_name.text
                    if first_name is not None:
                        author_name = f"{first_name.text} {author_name}"
                    authors.append(author_name)
            
            abstract_obj = PubMedAbstract(
                pmid=pmid,
                title=title,
                abstract=abstract,
                authors=authors if authors else None,
                journal=journal,
                pub_year=pub_year
            )
            
            return abstract_obj
            
        except Exception as e:
            print(f"Error parsing article: {e}")
            return None


# Singleton pattern
_client: Optional[PubMedClient] = None

def get_pubmed_client(api_key: Optional[str] = None, email: Optional[str] = None) -> PubMedClient:
    """Get singleton PubMed client instance."""
    global _client
    if _client is None:
        _client = PubMedClient(api_key=api_key, email=email)
    return _client
