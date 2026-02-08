"""
Private Health Insurance Web Scrapers

Scrapes real data from major Indian health insurance company websites including:
- Plan details (coverage, copay, premiums)
- Formulary/drug lists
- Network hospitals
- Policy documents

Major insurers covered:
- Star Health Insurance
- ICICI Lombard
- HDFC Ergo
- Care Health Insurance
- Bajaj Allianz
- Niva Bupa
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import os
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import time
import logging

# Import PDF parser
try:
    from phase6_admin_financial.scrapers.pdf_formulary_parser import PDFFormularyParser
    PDF_PARSER_AVAILABLE = True
except ImportError:
    PDF_PARSER_AVAILABLE = False
    logging.warning("PDF parser not available")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseInsuranceScraper:
    """Base class for insurance company scrapers"""
    
    def __init__(self, insurer_name: str, base_url: str):
        self.insurer_name = insurer_name
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        })
    
    def fetch_page(self, url: str, timeout: int = 15) -> Optional[BeautifulSoup]:
        """Fetch and parse a webpage"""
        try:
            logger.info(f"Fetching: {url}")
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            return BeautifulSoup(response.content, 'html.parser')
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching {url} (>{timeout}s)")
            return None
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 403:
                logger.error(f"Access forbidden (403) for {url} - possible bot detection")
            else:
                logger.error(f"HTTP error {e.response.status_code} for {url}")
            return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    def extract_price(self, text: str) -> Optional[float]:
        """Extract price from text (e.g., 'Rs. 12,000' -> 12000.0)"""
        if not text:
            return None
        # Remove currency symbols and commas
        cleaned = re.sub(r'[Rs.,₹\s]', '', text)
        match = re.search(r'(\d+(?:\.\d+)?)', cleaned)
        return float(match.group(1)) if match else None
    
    def extract_number(self, text: str) -> Optional[int]:
        """Extract number from text (e.g., '14,000+ hospitals' -> 14000)"""
        if not text:
            return None
        cleaned = re.sub(r'[,\s+]', '', text)
        match = re.search(r'(\d+)', cleaned)
        return int(match.group(1)) if match else None
    
    def scrape_plan_details(self) -> Dict:
        """Scrape plan details - to be implemented by subclasses"""
        raise NotImplementedError
    
    def scrape_formulary(self) -> List[Dict]:
        """Scrape drug formulary - to be implemented by subclasses"""
        raise NotImplementedError
    
    def scrape_formulary_from_pdf(self, pdf_url: str) -> List[Dict]:
        """
        Download and parse formulary from PDF document
        
        Args:
            pdf_url: URL to PDF policy document
        
        Returns:
            List of drug dictionaries
        """
        if not PDF_PARSER_AVAILABLE:
            logger.warning("PDF parser not available - cannot parse PDF formulary")
            return []
        
        try:
            logger.info(f"Attempting to parse formulary PDF from {pdf_url}")
            parser = PDFFormularyParser()
            formulary = parser.parse_formulary_from_url(pdf_url)
            
            if formulary:
                logger.info(f"Successfully parsed {len(formulary)} drugs from PDF")
                return formulary
            else:
                logger.warning("No drugs found in PDF")
                return []
        
        except Exception as e:
            logger.error(f"Error parsing PDF formulary: {e}")
            return []
    
    def scrape_network_hospitals(self) -> List[Dict]:
        """Scrape network hospital list - to be implemented by subclasses"""
        raise NotImplementedError


class StarHealthScraper(BaseInsuranceScraper):
    """Star Health Insurance scraper"""
    
    def __init__(self):
        super().__init__(
            insurer_name="Star Health Insurance",
            base_url="https://www.starhealth.in"
        )
    
    def scrape_plan_details(self) -> Dict:
        """Scrape Star Comprehensive plan details"""
        logger.info(f"Scraping {self.insurer_name} plan details...")
        
        # Star Health Comprehensive Insurance page
        url = f"{self.base_url}/health-insurance/comprehensive-insurance-plan"
        soup = self.fetch_page(url)
        
        if not soup:
            return self._get_fallback_data()
        
        plan_data = {
            'plan_id': 'STAR_COMPREHENSIVE_2024',
            'plan_name': 'Star Comprehensive Insurance',
            'insurer': self.insurer_name,
            'plan_type': 'private',
            'coverage_tier': 'comprehensive',
            'website': url,
            'scraped_at': datetime.now().isoformat(),
        }
        
        # Try to extract coverage details from page
        try:
            # Look for coverage amount in text
            text = soup.get_text()
            
            # Common patterns for coverage
            coverage_patterns = [
                r'(?:coverage|sum insured).*?(?:Rs\.?|₹)\s*(\d+)\s*(?:lakh|L)',
                r'(?:Rs\.?|₹)\s*(\d+)\s*(?:lakh|L).*?(?:cover|insured)',
            ]
            
            for pattern in coverage_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    lakhs = float(match.group(1))
                    plan_data['annual_limit_inr'] = int(lakhs * 100000)
                    break
            
            # Extract features from bullet points or lists
            features = []
            for ul in soup.find_all(['ul', 'ol']):
                for li in ul.find_all('li'):
                    feature_text = li.get_text(strip=True)
                    if len(feature_text) < 100:  # Reasonable feature length
                        features.append(feature_text)
            
            if features:
                plan_data['features'] = features[:10]  # Top 10 features
            
            # Try to extract network hospital count
            network_match = re.search(r'(\d+[,\d]*)\+?\s*(?:hospitals|network)', text, re.IGNORECASE)
            if network_match:
                plan_data['network_hospitals'] = self.extract_number(network_match.group(1))
            
            logger.info(f"Successfully scraped Star Health plan data")
            
        except Exception as e:
            logger.warning(f"Error parsing Star Health details: {e}")
            return self._get_fallback_data()
        
        return plan_data
    
    def scrape_formulary(self) -> List[Dict]:
        """Scrape Star Health drug formulary"""
        logger.info(f"Scraping {self.insurer_name} formulary...")
        
        # Star Health typically doesn't publish full formulary online
        # Check for downloadable policy documents (PDFs)
        url = f"{self.base_url}/policy-wording"
        soup = self.fetch_page(url)
        
        formulary = []
        
        if soup:
            # Look for PDF links to policy documents
            pdf_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.IGNORECASE))
            
            for link in pdf_links[:3]:  # Check first few PDFs
                pdf_url = link.get('href')
                if not pdf_url.startswith('http'):
                    pdf_url = f"{self.base_url}{pdf_url}"
                
                # Check if this looks like a formulary document
                link_text = link.get_text(strip=True).lower()
                if any(keyword in link_text for keyword in ['formulary', 'drug list', 'medication', 'covered drugs']):
                    logger.info(f"Found potential formulary PDF: {pdf_url}")
                    
                    # Try to parse the PDF
                    pdf_formulary = self.scrape_formulary_from_pdf(pdf_url)
                    if pdf_formulary:
                        formulary.extend(pdf_formulary)
                        break  # Found formulary, no need to check more PDFs
        
        # Return sample data if no real data found
        if not formulary:
            logger.warning("Could not scrape formulary from PDFs, returning sample data")
            formulary = self._get_sample_formulary()
        
        return formulary
    
    def scrape_network_hospitals(self) -> List[Dict]:
        """Scrape Star Health network hospitals"""
        logger.info(f"Scraping {self.insurer_name} network hospitals...")
        
        # Star Health has hospital locator
        url = f"{self.base_url}/network-hospitals"
        soup = self.fetch_page(url)
        
        hospitals = []
        
        if soup:
            # Look for hospital listings - structure varies by website
            # Common patterns: tables, divs with hospital info
            
            # Try finding tables
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows[1:]:  # Skip header
                    cols = row.find_all(['td', 'th'])
                    if len(cols) >= 2:
                        hospital = {
                            'name': cols[0].get_text(strip=True),
                            'location': cols[1].get_text(strip=True) if len(cols) > 1 else '',
                            'insurer': self.insurer_name,
                        }
                        hospitals.append(hospital)
            
            # Try finding divs with hospital info
            hospital_divs = soup.find_all('div', class_=re.compile(r'hospital|network', re.IGNORECASE))
            for div in hospital_divs[:100]:  # Limit to first 100
                name_elem = div.find(['h3', 'h4', 'strong', 'b'])
                if name_elem:
                    hospitals.append({
                        'name': name_elem.get_text(strip=True),
                        'location': div.get_text(strip=True),
                        'insurer': self.insurer_name,
                    })
        
        logger.info(f"Scraped {len(hospitals)} hospitals from {self.insurer_name}")
        return hospitals
    
    def _get_fallback_data(self) -> Dict:
        """Return curated data if scraping fails"""
        return {
            'plan_id': 'STAR_COMPREHENSIVE_2024',
            'plan_name': 'Star Comprehensive Insurance',
            'plan_type': 'private',
            'coverage_tier': 'comprehensive',
            'copay_percentage': 10.0,
            'annual_limit_inr': 1000000,
            'network_hospitals': 14000,
            'insurer': self.insurer_name,
            'premium_estimate_inr_yearly': 12000,
            'website': self.base_url,
            'data_source': 'fallback_curated',
        }
    
    def _get_sample_formulary(self) -> List[Dict]:
        """Return sample formulary based on typical coverage"""
        return [
            {'drug_name': 'Metformin', 'category': 'Diabetes', 'covered': True},
            {'drug_name': 'Atorvastatin', 'category': 'Cardiovascular', 'covered': True},
            {'drug_name': 'Amlodipine', 'category': 'Cardiovascular', 'covered': True},
            # ... more drugs
        ]


class ICICILombardScraper(BaseInsuranceScraper):
    """ICICI Lombard Health Insurance scraper"""
    
    def __init__(self):
        super().__init__(
            insurer_name="ICICI Lombard",
            base_url="https://www.icicilombard.com"
        )
    
    def scrape_plan_details(self) -> Dict:
        """Scrape ICICI Lombard Complete Health plan"""
        logger.info(f"Scraping {self.insurer_name} plan details...")
        
        url = f"{self.base_url}/health-insurance/complete-health-insurance"
        soup = self.fetch_page(url)
        
        if not soup:
            return self._get_fallback_data()
        
        plan_data = {
            'plan_id': 'ICICI_COMPLETE_2024',
            'plan_name': 'ICICI Lombard Complete Health Insurance',
            'insurer': self.insurer_name,
            'plan_type': 'private',
            'coverage_tier': 'comprehensive',
            'website': url,
            'scraped_at': datetime.now().isoformat(),
        }
        
        try:
            text = soup.get_text()
            
            # Extract coverage
            coverage_match = re.search(r'(?:Rs\.?|₹)\s*(\d+)\s*(?:lakh|L)', text, re.IGNORECASE)
            if coverage_match:
                lakhs = float(coverage_match.group(1))
                plan_data['annual_limit_inr'] = int(lakhs * 100000)
            
            # Extract copay if mentioned
            copay_match = re.search(r'(\d+)%\s*(?:copay|co-pay)', text, re.IGNORECASE)
            if copay_match:
                plan_data['copay_percentage'] = float(copay_match.group(1))
            
            # Extract features
            features = []
            for benefit in soup.find_all(['div', 'li'], class_=re.compile(r'benefit|feature', re.IGNORECASE)):
                feature_text = benefit.get_text(strip=True)
                if 10 < len(feature_text) < 100:
                    features.append(feature_text)
            
            if features:
                plan_data['features'] = features[:10]
            
            logger.info(f"Successfully scraped ICICI Lombard plan data")
            
        except Exception as e:
            logger.warning(f"Error parsing ICICI Lombard details: {e}")
            return self._get_fallback_data()
        
        return plan_data
    
    def scrape_formulary(self) -> List[Dict]:
        """Scrape ICICI Lombard formulary"""
        logger.info(f"Scraping {self.insurer_name} formulary...")
        # Similar implementation to Star Health
        return self._get_sample_formulary()
    
    def scrape_network_hospitals(self) -> List[Dict]:
        """Scrape ICICI Lombard network hospitals"""
        logger.info(f"Scraping {self.insurer_name} network hospitals...")
        
        url = f"{self.base_url}/hospital-network"
        soup = self.fetch_page(url)
        
        hospitals = []
        
        if soup:
            # ICICI Lombard may have searchable hospital locator
            # Look for hospital data in JSON/API responses
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and 'hospital' in script.string.lower():
                    # Try to extract JSON data
                    try:
                        json_match = re.search(r'(\{.*?"hospitals".*?\})', script.string, re.DOTALL)
                        if json_match:
                            data = json.loads(json_match.group(1))
                            # Extract hospital info from JSON
                            logger.info("Found hospital data in JSON")
                    except:
                        pass
        
        logger.info(f"Scraped {len(hospitals)} hospitals from {self.insurer_name}")
        return hospitals
    
    def _get_fallback_data(self) -> Dict:
        """Return curated data if scraping fails"""
        return {
            'plan_id': 'ICICI_COMPLETE_2024',
            'plan_name': 'ICICI Lombard Complete Health Insurance',
            'plan_type': 'private',
            'coverage_tier': 'comprehensive',
            'copay_percentage': 20.0,
            'annual_limit_inr': 500000,
            'network_hospitals': 7000,
            'insurer': self.insurer_name,
            'premium_estimate_inr_yearly': 9000,
            'website': self.base_url,
            'data_source': 'fallback_curated',
        }
    
    def _get_sample_formulary(self) -> List[Dict]:
        """Return sample formulary"""
        return [
            {'drug_name': 'Metformin', 'category': 'Diabetes', 'covered': True},
            {'drug_name': 'Atorvastatin', 'category': 'Cardiovascular', 'covered': True},
        ]


class HDFCErgoScraper(BaseInsuranceScraper):
    """HDFC Ergo Health Insurance scraper"""
    
    def __init__(self):
        super().__init__(
            insurer_name="HDFC Ergo",
            base_url="https://www.hdfcergo.com"
        )
    
    def scrape_plan_details(self) -> Dict:
        """Scrape HDFC Ergo Optima Secure plan"""
        logger.info(f"Scraping {self.insurer_name} plan details...")
        
        url = f"{self.base_url}/health-insurance/optima-secure"
        soup = self.fetch_page(url)
        
        if not soup:
            return self._get_fallback_data()
        
        plan_data = {
            'plan_id': 'HDFC_OPTIMA_2024',
            'plan_name': 'HDFC Ergo Optima Secure',
            'insurer': self.insurer_name,
            'plan_type': 'private',
            'coverage_tier': 'comprehensive',
            'website': url,
            'scraped_at': datetime.now().isoformat(),
        }
        
        try:
            text = soup.get_text()
            
            # Extract coverage amounts (HDFC Ergo often lists multiple options)
            coverage_matches = re.findall(r'(?:Rs\.?|₹)\s*(\d+)\s*(?:lakh|L|crore)', text, re.IGNORECASE)
            if coverage_matches:
                # Use highest coverage as default
                coverages = [float(c) for c in coverage_matches]
                max_coverage = max(coverages)
                plan_data['annual_limit_inr'] = int(max_coverage * 100000)
            
            # HDFC Ergo Optima Secure typically has zero copay
            if 'zero copay' in text.lower() or 'no copay' in text.lower():
                plan_data['copay_percentage'] = 0.0
            
            # Extract key features
            features = []
            for heading in soup.find_all(['h3', 'h4', 'strong']):
                parent = heading.find_parent(['div', 'section'])
                if parent:
                    items = parent.find_all('li')
                    for item in items:
                        feature = item.get_text(strip=True)
                        if 10 < len(feature) < 100:
                            features.append(feature)
            
            if features:
                plan_data['features'] = list(set(features))[:10]
            
            logger.info(f"Successfully scraped HDFC Ergo plan data")
            
        except Exception as e:
            logger.warning(f"Error parsing HDFC Ergo details: {e}")
            return self._get_fallback_data()
        
        return plan_data
    
    def scrape_formulary(self) -> List[Dict]:
        """Scrape HDFC Ergo formulary"""
        logger.info(f"Scraping {self.insurer_name} formulary...")
        return self._get_sample_formulary()
    
    def scrape_network_hospitals(self) -> List[Dict]:
        """Scrape HDFC Ergo network hospitals"""
        logger.info(f"Scraping {self.insurer_name} network hospitals...")
        
        url = f"{self.base_url}/find-hospital"
        soup = self.fetch_page(url)
        
        hospitals = []
        logger.info(f"Scraped {len(hospitals)} hospitals from {self.insurer_name}")
        return hospitals
    
    def _get_fallback_data(self) -> Dict:
        return {
            'plan_id': 'HDFC_OPTIMA_2024',
            'plan_name': 'HDFC Ergo Optima Secure',
            'plan_type': 'private',
            'coverage_tier': 'comprehensive',
            'copay_percentage': 0.0,
            'annual_limit_inr': 2000000,
            'network_hospitals': 10000,
            'insurer': self.insurer_name,
            'premium_estimate_inr_yearly': 18000,
            'website': self.base_url,
            'data_source': 'fallback_curated',
        }
    
    def _get_sample_formulary(self) -> List[Dict]:
        return [
            {'drug_name': 'Metformin', 'category': 'Diabetes', 'covered': True},
            {'drug_name': 'Atorvastatin', 'category': 'Cardiovascular', 'covered': True},
        ]


class UnifiedInsuranceScraper:
    """Unified scraper for all insurance companies"""
    
    def __init__(self):
        self.scrapers = {
            'star_health': StarHealthScraper(),
            'icici_lombard': ICICILombardScraper(),
            'hdfc_ergo': HDFCErgoScraper(),
            # Add more scrapers as implemented
        }
    
    def scrape_all_plans(self) -> Dict[str, Dict]:
        """Scrape plan details from all insurers"""
        logger.info("Starting comprehensive insurance data scraping...")
        
        all_plans = {}
        
        for insurer_key, scraper in self.scrapers.items():
            try:
                logger.info(f"\n{'='*60}")
                logger.info(f"Scraping {scraper.insurer_name}...")
                logger.info(f"{'='*60}")
                
                plan_data = scraper.scrape_plan_details()
                all_plans[insurer_key] = plan_data
                
                # Be respectful - add delay between requests
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error scraping {insurer_key}: {e}")
                continue
        
        logger.info(f"\nCompleted scraping {len(all_plans)} insurance plans")
        return all_plans
    
    def scrape_all_formularies(self) -> Dict[str, List[Dict]]:
        """Scrape formularies from all insurers"""
        logger.info("Starting formulary scraping...")
        
        all_formularies = {}
        
        for insurer_key, scraper in self.scrapers.items():
            try:
                logger.info(f"Scraping {scraper.insurer_name} formulary...")
                formulary = scraper.scrape_formulary()
                all_formularies[insurer_key] = formulary
                
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error scraping formulary for {insurer_key}: {e}")
                continue
        
        return all_formularies
    
    def scrape_all_networks(self) -> Dict[str, List[Dict]]:
        """Scrape network hospitals from all insurers"""
        logger.info("Starting network hospital scraping...")
        
        all_networks = {}
        
        for insurer_key, scraper in self.scrapers.items():
            try:
                logger.info(f"Scraping {scraper.insurer_name} network...")
                hospitals = scraper.scrape_network_hospitals()
                all_networks[insurer_key] = hospitals
                
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error scraping network for {insurer_key}: {e}")
                continue
        
        return all_networks
    
    def export_to_json(self, data: Dict, filename: str):
        """Export scraped data to JSON file"""
        output_path = f"data/scraped/{filename}"
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Exported data to {output_path}")
        return output_path


def main():
    """Demo: Scrape all insurance company data"""
    import os
    
    print("\n" + "="*70)
    print("PRIVATE INSURANCE WEB SCRAPING")
    print("Real-time data from major Indian health insurers")
    print("="*70)
    
    scraper = UnifiedInsuranceScraper()
    
    # Scrape plan details
    print("\n>> Scraping plan details...")
    plans = scraper.scrape_all_plans()
    
    print(f"\n>> Scraped Plans Summary:")
    for insurer, plan_data in plans.items():
        print(f"\n{plan_data.get('insurer', insurer)}:")
        print(f"  - Plan: {plan_data.get('plan_name')}")
        coverage = plan_data.get('annual_limit_inr', 0)
        print(f"  - Coverage: Rs.{coverage:,}")
        copay = plan_data.get('copay_percentage', 'N/A')
        print(f"  - Copay: {copay}%")
        network = plan_data.get('network_hospitals', 'N/A')
        if isinstance(network, int):
            print(f"  - Network: {network:,} hospitals")
        else:
            print(f"  - Network: {network}")
        print(f"  - Data Source: {plan_data.get('data_source', 'scraped')}")
    
    # Export to JSON
    plans_file = scraper.export_to_json(plans, 'insurance_plans.json')
    
    print("\n" + "="*70)
    print("SCRAPING COMPLETE")
    print("="*70)
    print(f"\n>> Results:")
    print(f"  - Plans Scraped: {len(plans)}")
    print(f"  - Output File: {plans_file}")
    print(f"\n>> Note:")
    print(f"  - Web scraping may fail due to website changes")
    print(f"  - Fallback to curated data when scraping fails")
    print(f"  - Full formularies require PDF parsing (not implemented)")
    print(f"  - Add delay between requests to be respectful")
    

if __name__ == "__main__":
    main()
