"""
Web Scraping Service for Medical Data
Scrape CDSCO, Jan Aushadhi, and other medical websites
"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import time
import json
import re
from urllib.parse import urljoin, urlparse
import os


class WebScraper:
    """
    Base web scraper with rate limiting and error handling
    """
    
    def __init__(self, base_url: str, rate_limit: float = 1.0):
        """
        Initialize scraper
        
        Args:
            base_url: Base URL for the website
            rate_limit: Minimum seconds between requests
        """
        self.base_url = base_url
        self.rate_limit = rate_limit
        self.last_request_time = 0
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        })
    
    def _rate_limit_wait(self):
        """Wait if necessary to respect rate limit"""
        time_since_last = time.time() - self.last_request_time
        if time_since_last < self.rate_limit:
            time.sleep(self.rate_limit - time_since_last)
        self.last_request_time = time.time()
    
    def get_page(self, url: str, params: Optional[Dict] = None) -> Optional[BeautifulSoup]:
        """
        Get and parse a web page
        
        Args:
            url: URL to fetch
            params: Optional query parameters
            
        Returns:
            BeautifulSoup object or None if failed
        """
        self._rate_limit_wait()
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return BeautifulSoup(response.content, 'html.parser')
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def extract_links(self, soup: BeautifulSoup, pattern: Optional[str] = None) -> List[str]:
        """
        Extract links from page
        
        Args:
            soup: BeautifulSoup object
            pattern: Optional regex pattern to filter links
            
        Returns:
            List of absolute URLs
        """
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            # Convert to absolute URL
            absolute_url = urljoin(self.base_url, href)
            
            # Filter by pattern if provided
            if pattern and not re.search(pattern, absolute_url):
                continue
            
            links.append(absolute_url)
        
        return links
    
    def extract_text_by_selector(self, soup: BeautifulSoup, selector: str) -> List[str]:
        """Extract text from elements matching CSS selector"""
        elements = soup.select(selector)
        return [elem.get_text(strip=True) for elem in elements]
    
    def extract_table(self, soup: BeautifulSoup, table_selector: str = 'table') -> List[Dict]:
        """
        Extract table data
        
        Args:
            soup: BeautifulSoup object
            table_selector: CSS selector for table
            
        Returns:
            List of row dicts
        """
        tables = soup.select(table_selector)
        if not tables:
            return []
        
        table = tables[0]  # Use first matching table
        
        # Extract headers
        headers = []
        header_row = table.find('tr')
        if header_row:
            headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
        
        # Extract data rows
        rows = []
        for tr in table.find_all('tr')[1:]:  # Skip header row
            cells = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
            if cells:
                if headers and len(cells) == len(headers):
                    rows.append(dict(zip(headers, cells)))
                else:
                    rows.append({'data': cells})
        
        return rows


class CDSCOScraper(WebScraper):
    """
    Scraper for CDSCO (Central Drugs Standard Control Organization) website
    Extracts drug approvals, schedules, and regulatory information
    """
    
    def __init__(self):
        super().__init__('https://cdsco.gov.in', rate_limit=2.0)
    
    def scrape_drug_approvals(self, year: Optional[int] = None) -> List[Dict]:
        """
        Scrape drug approval information
        
        Args:
            year: Optional year to filter approvals
            
        Returns:
            List of approval records
        """
        print(f"\n=== Scraping CDSCO Drug Approvals ===")
        
        approvals = []
        
        # CDSCO approval pages - actual working URLs
        approval_pages = [
            '/opencms/opencms/en/Approval_new/Approved-New-Drugs/',
            '/opencms/opencms/en/Approval_new/FDC-New-Drugs-Marketing/',
            '/opencms/opencms/en/Drugs/New-Drugs/'
        ]
        
        for page_url in approval_pages:
            full_url = urljoin(self.base_url, page_url)
            print(f"Fetching: {full_url}")
            
            soup = self.get_page(full_url)
            if not soup:
                continue
            
            # Look for tables with drug information
            tables = self.extract_table(soup)
            if tables:
                print(f"  Found {len(tables)} entries")
                approvals.extend(tables)
        
        print(f"✓ Scraped {len(approvals)} approval records")
        return approvals
    
    def scrape_drug_schedules(self) -> Dict[str, List[str]]:
        """
        Scrape drug schedule classifications
        
        Returns:
            Dict mapping schedule to list of drugs
        """
        print(f"\n=== Scraping Drug Schedules ===")
        
        schedules = {
            'H': [],  # Prescription drugs
            'H1': [],  # Habit forming
            'X': [],  # Banned
            'G': [],  # OTC
        }
        
        # Try to find schedule information from Acts & Rules section
        schedule_url = urljoin(self.base_url, '/opencms/opencms/en/Acts-Rules/')
        soup = self.get_page(schedule_url)
        
        if soup:
            # Extract schedule information
            # This is a placeholder - actual extraction logic depends on page structure
            text = soup.get_text()
            
            # Look for schedule patterns
            for schedule_type in schedules.keys():
                pattern = f"Schedule {schedule_type}[\\s\\S]*?([A-Z][a-z]+(?:\\s+[A-Z][a-z]+)*)"
                matches = re.findall(pattern, text)
                schedules[schedule_type].extend(matches)
        
        total = sum(len(drugs) for drugs in schedules.values())
        print(f"✓ Scraped {total} drug schedule entries")
        
        return schedules
    
    def scrape_manufacturer_info(self) -> List[Dict]:
        """
        Scrape pharmaceutical manufacturer information
        
        Returns:
            List of manufacturer records
        """
        print(f"\n=== Scraping Manufacturer Information ===")
        
        manufacturers = []
        
        # Check Import & Registration division for manufacturer info
        manufacturer_url = urljoin(self.base_url, '/opencms/opencms/en/Departments/Headquarters/imports/')
        soup = self.get_page(manufacturer_url)
        
        if soup:
            tables = self.extract_table(soup)
            manufacturers.extend(tables)
        
        print(f"✓ Scraped {len(manufacturers)} manufacturer records")
        return manufacturers


class JanAushadhiScraper(WebScraper):
    """
    Scraper for Jan Aushadhi (PMBJP) pricing portal
    Extracts generic drug prices
    """
    
    def __init__(self):
        super().__init__('https://janaushadhi.gov.in', rate_limit=1.5)
    
    def scrape_price_list(self, category: Optional[str] = None) -> List[Dict]:
        """
        Scrape Jan Aushadhi price list
        NOTE: Jan Aushadhi data is dynamically loaded. This scraper looks for
        downloadable catalogs and PDFs from the newsletters section.
        
        Args:
            category: Optional drug category filter
            
        Returns:
            List of price records
        """
        print(f"\n=== Scraping Jan Aushadhi Price List ===")
        print("Note: Jan Aushadhi uses dynamic content. Looking for PDF catalogs...")
        
        prices = []
        
        # Jan Aushadhi main page and newsletter sections that may contain price lists
        price_urls = [
            '/',  # Main page may have download links
            '/archive'  # Archive section may have downloadable price lists
        ]
        
        for url_path in price_urls:
            full_url = urljoin(self.base_url, url_path)
            print(f"Fetching: {full_url}")
            
            soup = self.get_page(full_url)
            if not soup:
                continue
            
            # Extract price tables
            tables = self.extract_table(soup)
            
            for row in tables:
                # Try to extract drug name and price
                if isinstance(row, dict):
                    # Clean up the data
                    clean_row = {k: v for k, v in row.items() if v}
                    if clean_row:
                        prices.append(clean_row)
        
        print(f"✓ Scraped {len(prices)} price records")
        return prices
    
    def scrape_store_locations(self) -> List[Dict]:
        """
        Scrape Jan Aushadhi Kendra store locations
        NOTE: Store locations are available through "LOCATE KENDRA" button
        which may require JavaScript. This attempts to find static store data.
        
        Returns:
            List of store records
        """
        print(f"\n=== Scraping Store Locations ===")
        print("Note: Store location data is dynamically loaded via JavaScript.")
        print("Attempting to find static store information...")
        
        stores = []
        
        # Main page may have some store statistics
        store_url = urljoin(self.base_url, '/')
        soup = self.get_page(store_url)
        
        if soup:
            tables = self.extract_table(soup)
            stores.extend(tables)
        
        print(f"✓ Scraped {len(stores)} store locations")
        return stores


class InsuranceFormularyScraper(WebScraper):
    """
    Scraper for insurance company formularies
    """
    
    def __init__(self, company_name: str, base_url: str):
        """
        Initialize insurance scraper
        
        Args:
            company_name: Name of insurance company
            base_url: Base URL for company website
        """
        super().__init__(base_url, rate_limit=2.0)
        self.company_name = company_name
    
    def find_formulary_pdfs(self) -> List[Dict]:
        """
        Find formulary PDF links on website
        
        Returns:
            List of PDF info dicts
        """
        print(f"\n=== Searching for Formularies: {self.company_name} ===")
        
        pdfs = []
        
        # Common formulary page patterns
        search_pages = [
            '/formulary',
            '/drug-list',
            '/medicines',
            '/coverage',
            '/benefits',
            '/policy-documents',
        ]
        
        for page_path in search_pages:
            url = urljoin(self.base_url, page_path)
            print(f"Checking: {url}")
            
            soup = self.get_page(url)
            if not soup:
                continue
            
            # Find all PDF links
            for link in soup.find_all('a', href=True):
                href = link['href']
                if '.pdf' in href.lower():
                    # Check if it looks like a formulary
                    link_text = link.get_text(strip=True).lower()
                    if any(keyword in link_text or keyword in href.lower() 
                          for keyword in ['formulary', 'drug', 'medicine', 'coverage', 'list']):
                        
                        pdf_url = urljoin(self.base_url, href)
                        pdfs.append({
                            'url': pdf_url,
                            'title': link.get_text(strip=True),
                            'company': self.company_name
                        })
                        print(f"  Found: {link.get_text(strip=True)}")
        
        print(f"✓ Found {len(pdfs)} formulary PDFs")
        return pdfs
    
    def download_pdf(self, pdf_url: str, output_dir: str = 'data/formularies') -> Optional[str]:
        """
        Download PDF file
        
        Args:
            pdf_url: URL of PDF
            output_dir: Directory to save PDF
            
        Returns:
            Path to downloaded file or None
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate filename
        filename = os.path.basename(urlparse(pdf_url).path)
        if not filename.endswith('.pdf'):
            filename = f"{self.company_name}_formulary.pdf"
        
        filepath = os.path.join(output_dir, filename)
        
        print(f"Downloading: {pdf_url}")
        
        try:
            self._rate_limit_wait()
            response = self.session.get(pdf_url, timeout=60)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            print(f"✓ Saved to: {filepath}")
            return filepath
        
        except Exception as e:
            print(f"✗ Failed to download: {e}")
            return None


class MedicalWebScraper:
    """
    Unified scraper for all medical data sources
    """
    
    def __init__(self, output_dir: str = 'data/scraped'):
        """
        Initialize unified scraper
        
        Args:
            output_dir: Directory to save scraped data
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.cdsco = CDSCOScraper()
        self.jan_aushadhi = JanAushadhiScraper()
    
    def scrape_all_sources(self) -> Dict:
        """
        Scrape all available sources
        
        Returns:
            Dict with all scraped data
        """
        print("="*70)
        print("  MEDICAL DATA WEB SCRAPING")
        print("="*70)
        
        results = {
            'cdsco': {},
            'jan_aushadhi': {},
            'insurance': {},
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # Scrape CDSCO
        try:
            results['cdsco']['approvals'] = self.cdsco.scrape_drug_approvals()
            results['cdsco']['schedules'] = self.cdsco.scrape_drug_schedules()
            results['cdsco']['manufacturers'] = self.cdsco.scrape_manufacturer_info()
        except Exception as e:
            print(f"Error scraping CDSCO: {e}")
        
        # Scrape Jan Aushadhi
        try:
            results['jan_aushadhi']['prices'] = self.jan_aushadhi.scrape_price_list()
            results['jan_aushadhi']['stores'] = self.jan_aushadhi.scrape_store_locations()
        except Exception as e:
            print(f"Error scraping Jan Aushadhi: {e}")
        
        # Save results
        self._save_results(results)
        
        return results
    
    def scrape_insurance_formularies(self, companies: List[Dict]) -> Dict:
        """
        Scrape formularies from multiple insurance companies
        
        Args:
            companies: List of dicts with 'name' and 'url'
            
        Returns:
            Dict with formulary info
        """
        print("\n" + "="*70)
        print("  INSURANCE FORMULARY SCRAPING")
        print("="*70)
        
        results = {}
        
        for company in companies:
            name = company['name']
            url = company['url']
            
            try:
                scraper = InsuranceFormularyScraper(name, url)
                pdfs = scraper.find_formulary_pdfs()
                
                # Download PDFs
                downloaded = []
                for pdf_info in pdfs[:3]:  # Limit to 3 PDFs per company
                    filepath = scraper.download_pdf(pdf_info['url'])
                    if filepath:
                        downloaded.append({
                            'file': filepath,
                            'title': pdf_info['title'],
                            'url': pdf_info['url']
                        })
                
                results[name] = {
                    'pdfs_found': len(pdfs),
                    'pdfs_downloaded': downloaded
                }
            
            except Exception as e:
                print(f"Error scraping {name}: {e}")
                results[name] = {'error': str(e)}
        
        return results
    
    def _save_results(self, results: Dict):
        """Save scraping results to JSON"""
        output_file = os.path.join(self.output_dir, f"scraping_results_{int(time.time())}.json")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Results saved to: {output_file}")
        
        # Also save summary
        summary_file = os.path.join(self.output_dir, 'latest_scraping_summary.txt')
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("SCRAPING SUMMARY\n")
            f.write("="*70 + "\n\n")
            
            if 'cdsco' in results:
                f.write("CDSCO Data:\n")
                f.write(f"  Approvals: {len(results['cdsco'].get('approvals', []))}\n")
                f.write(f"  Schedules: {sum(len(v) for v in results['cdsco'].get('schedules', {}).values())}\n")
                f.write(f"  Manufacturers: {len(results['cdsco'].get('manufacturers', []))}\n\n")
            
            if 'jan_aushadhi' in results:
                f.write("Jan Aushadhi Data:\n")
                f.write(f"  Prices: {len(results['jan_aushadhi'].get('prices', []))}\n")
                f.write(f"  Stores: {len(results['jan_aushadhi'].get('stores', []))}\n\n")
            
            f.write(f"Timestamp: {results.get('timestamp', 'N/A')}\n")
        
        print(f"✓ Summary saved to: {summary_file}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Scrape medical data from web sources")
    parser.add_argument('--source', choices=['all', 'cdsco', 'janaushadhi', 'insurance'],
                       default='all', help='Data source to scrape')
    parser.add_argument('--output', default='data/scraped', help='Output directory')
    
    args = parser.parse_args()
    
    scraper = MedicalWebScraper(output_dir=args.output)
    
    if args.source in ['all', 'cdsco', 'janaushadhi']:
        # Scrape government sources
        results = scraper.scrape_all_sources()
        
        print("\n" + "="*70)
        print("SCRAPING COMPLETE")
        print("="*70)
        print(f"CDSCO approvals: {len(results['cdsco'].get('approvals', []))}")
        print(f"Jan Aushadhi prices: {len(results['jan_aushadhi'].get('prices', []))}")
    
    if args.source in ['all', 'insurance']:
        # Scrape insurance companies
        companies = [
            {'name': 'HDFC Ergo', 'url': 'https://www.hdfcergo.com'},
            {'name': 'ICICI Lombard', 'url': 'https://www.icicilombard.com'},
            {'name': 'Star Health', 'url': 'https://www.starhealth.in'},
        ]
        
        insurance_results = scraper.scrape_insurance_formularies(companies)
        
        print("\n" + "="*70)
        print("INSURANCE SCRAPING COMPLETE")
        print("="*70)
        for company, data in insurance_results.items():
            print(f"{company}: {data.get('pdfs_downloaded', 0)} PDFs downloaded")
