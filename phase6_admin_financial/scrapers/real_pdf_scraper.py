"""
Real PDF Scraper for Insurance Companies

Scrapes actual insurance company websites to find and download PDF documents:
- Policy wordings
- Formulary lists
- Brochures
- Coverage documents
"""

import requests
from bs4 import BeautifulSoup
import re
from typing import List, Dict, Optional
import time
from datetime import datetime
import os
from urllib.parse import urljoin, urlparse

class RealPDFScraper:
    """Scrapes insurance websites for PDF documents"""
    
    def __init__(self, download_dir: str = "data/pdfs/insurers"):
        self.download_dir = download_dir
        os.makedirs(download_dir, exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def find_pdfs_on_page(self, url: str, keywords: List[str] = None) -> List[Dict[str, str]]:
        """Find all PDF links on a page"""
        if keywords is None:
            keywords = ['formulary', 'policy', 'wording', 'brochure', 'coverage', 
                       'drug', 'medication', 'benefit', 'schedule']
        
        try:
            print(f"\n>> Scanning: {url}")
            response = self.session.get(url, timeout=15)
            
            if response.status_code != 200:
                print(f"  [FAILED] Status {response.status_code}")
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            pdfs_found = []
            
            # Find all links
            for link in soup.find_all('a', href=True):
                href = link['href']
                
                # Check if it's a PDF
                if '.pdf' in href.lower():
                    # Get link text
                    link_text = link.get_text(strip=True)
                    
                    # Build full URL
                    full_url = urljoin(url, href)
                    
                    # Check if relevant
                    relevant = False
                    pdf_type = 'other'
                    
                    for keyword in keywords:
                        if keyword.lower() in link_text.lower() or keyword.lower() in href.lower():
                            relevant = True
                            
                            # Determine type
                            if keyword in ['formulary', 'drug', 'medication']:
                                pdf_type = 'formulary'
                            elif keyword in ['policy', 'wording']:
                                pdf_type = 'policy'
                            elif keyword in ['brochure']:
                                pdf_type = 'brochure'
                            elif keyword in ['benefit', 'coverage', 'schedule']:
                                pdf_type = 'coverage'
                            break
                    
                    if relevant:
                        pdfs_found.append({
                            'url': full_url,
                            'link_text': link_text,
                            'type': pdf_type
                        })
                        print(f"  [FOUND] {pdf_type.upper()}: {link_text[:50]}")
            
            print(f"  [TOTAL] {len(pdfs_found)} PDFs found")
            return pdfs_found
            
        except requests.RequestException as e:
            print(f"  [ERROR] {str(e)}")
            return []
    
    def download_pdf(self, pdf_url: str, insurer_name: str, pdf_type: str) -> Optional[Dict[str, any]]:
        """Download a PDF file"""
        try:
            print(f"\n>> Downloading: {pdf_url}")
            
            # Create filename
            parsed = urlparse(pdf_url)
            filename = os.path.basename(parsed.path)
            if not filename.endswith('.pdf'):
                filename = f"{insurer_name}_{pdf_type}_{int(time.time())}.pdf"
            
            # Clean filename
            filename = re.sub(r'[^\w\-.]', '_', filename)
            local_path = os.path.join(self.download_dir, insurer_name.replace(' ', '_').lower(), filename)
            
            # Create directory
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            # Download
            response = self.session.get(pdf_url, timeout=30, stream=True)
            
            if response.status_code != 200:
                print(f"  [FAILED] Status {response.status_code}")
                return None
            
            # Check content type
            content_type = response.headers.get('content-type', '')
            if 'pdf' not in content_type.lower():
                print(f"  [WARNING] Content-Type is {content_type}, not PDF")
            
            # Save file
            file_size = 0
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        file_size += len(chunk)
            
            print(f"  [SUCCESS] Downloaded {file_size} bytes to {local_path}")
            
            return {
                'pdf_url': pdf_url,
                'pdf_local_path': local_path,
                'pdf_type': pdf_type,
                'file_size_bytes': file_size,
                'download_status': 'downloaded',
                'downloaded_at': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"  [ERROR] {str(e)}")
            return None
    
    def scrape_insurer_pdfs(self, insurer_name: str, urls: List[str]) -> List[Dict]:
        """Scrape PDFs from multiple URLs for an insurer"""
        all_pdfs = []
        downloaded = []
        
        print(f"\n{'='*60}")
        print(f"Scraping PDFs for: {insurer_name}")
        print(f"{'='*60}")
        
        for url in urls:
            # Find PDFs on page
            pdfs = self.find_pdfs_on_page(url)
            all_pdfs.extend(pdfs)
            
            time.sleep(2)  # Be polite
        
        # Remove duplicates
        unique_pdfs = {pdf['url']: pdf for pdf in all_pdfs}.values()
        print(f"\n>> Total unique PDFs: {len(unique_pdfs)}")
        
        # Download PDFs
        for pdf in unique_pdfs:
            result = self.download_pdf(pdf['url'], insurer_name, pdf['type'])
            if result:
                downloaded.append(result)
            time.sleep(2)  # Be polite
        
        return downloaded


# Configuration for major Indian insurers
INSURER_URLS = {
    'Star Health': [
        'https://www.starhealth.in/health-insurance',
        'https://www.starhealth.in/downloads',
        'https://www.starhealth.in/support/policy-wordings',
    ],
    'HDFC Ergo': [
        'https://www.hdfcergo.com/health-insurance',
        'https://www.hdfcergo.com/downloads',
        'https://www.hdfcergo.com/claims/policy-wordings',
    ],
    'ICICI Lombard': [
        'https://www.icicilombard.com/health-insurance',
        'https://www.icicilombard.com/downloads',
        'https://www.icicilombard.com/support/policy-wordings',
    ],
    'Care Health': [
        'https://www.careinsurance.com/health-insurance-india.html',
        'https://www.careinsurance.com/downloads.html',
    ],
    'Niva Bupa': [
        'https://www.nivabupa.com/health-insurance-plans',
        'https://www.nivabupa.com/customer-support/downloads.html',
    ]
}


if __name__ == "__main__":
    print("\n" + "="*60)
    print("Real PDF Scraper for Insurance Companies")
    print("="*60)
    
    scraper = RealPDFScraper()
    
    # Test with one insurer
    print("\n>> Testing with HDFC Ergo...")
    test_urls = [
        'https://www.hdfcergo.com/health-insurance/optima-secure',
    ]
    
    pdfs = scraper.scrape_insurer_pdfs('HDFC Ergo', test_urls)
    
    print(f"\n{'='*60}")
    print(f"RESULTS")
    print(f"{'='*60}")
    print(f"Downloaded: {len(pdfs)} PDFs")
    
    for pdf in pdfs:
        print(f"\n  PDF: {pdf['pdf_type']}")
        print(f"  URL: {pdf['pdf_url']}")
        print(f"  Local: {pdf['pdf_local_path']}")
        print(f"  Size: {pdf['file_size_bytes']:,} bytes")
    
    print("\n" + "="*60 + "\n")
