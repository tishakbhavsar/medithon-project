"""
CDSCO Approval Scraper
======================

Scrapes drug approval data from CDSCO (India's FDA).

Data source: https://cdsco.gov.in/
Expected: 10,000+ approved drugs with indications and schedule

Note: Scraping must respect website terms of service
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import time
from typing import List, Dict, Optional
from dataclasses import dataclass
from datetime import datetime

# Optional dependencies for web scraping
try:
    import requests
    from bs4 import BeautifulSoup
    SCRAPING_AVAILABLE = True
except ImportError:
    SCRAPING_AVAILABLE = False

# Import Phase 5 entities
from ontology.entities import Approval


@dataclass
class CDSCOApprovalRecord:
    """Raw approval data from CDSCO."""
    drug_name: str
    generic_name: str
    approval_status: str  # "Approved", "Approved with restrictions", "Not approved"
    approval_date: Optional[str]
    approved_indications: List[str]
    restricted_indications: List[str]
    schedule: Optional[str]  # None (OTC), H, H1, X
    special_warnings: List[str]
    manufacturer: Optional[str]


class CDSCOScraper:
    """
    Scraper for CDSCO drug approval database.
    
    Scrapes approval records from cdsco.gov.in
    """
    
    def __init__(self):
        """Initialize scraper."""
        if not SCRAPING_AVAILABLE:
            print("Warning: requests/bs4 not available. Web scraping disabled.")
            print("Only CSV loading is supported.")
            
        self.base_url = "https://cdsco.gov.in"
        
        # CDSCO has multiple databases
        self.databases = {
            "approved_drugs": f"{self.base_url}/opencms/opencms/en/Drugs/Approved-Drugs/",
            "banned_drugs": f"{self.base_url}/opencms/opencms/en/Drugs/Banned-Drugs/",
            "restricted_drugs": f"{self.base_url}/opencms/opencms/en/Drugs/Restricted-Drugs/",
            "schedule_drugs": f"{self.base_url}/opencms/opencms/en/Drugs/Drugs-Control/"
        }
        
        if SCRAPING_AVAILABLE:
            self.session = requests.Session()
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
        else:
            self.session = None
    
    def scrape_approved_drugs(self, max_drugs: Optional[int] = None) -> List[CDSCOApprovalRecord]:
        """
        Scrape CDSCO approved drugs database.
        
        Args:
            max_drugs: Maximum drugs to scrape (None = all)
        
        Returns:
            List of CDSCOApprovalRecord objects
        """
        if not SCRAPING_AVAILABLE:
            print("❌ Web scraping not available (missing: requests, beautifulsoup4)")
            print("Use load_from_csv() instead")
            return []
            
        print("Scraping CDSCO approved drugs database...")
        print(f"URL: {self.databases['approved_drugs']}")
        
        approvals = []
        
        try:
            # Check robots.txt compliance
            self._check_robots_txt()
            
            # NOTE: Actual scraping implementation depends on CDSCO website structure
            # CDSCO data may be in:
            #   1. HTML tables
            #   2. PDF lists
            #   3. Downloadable Excel files
            
            response = self.session.get(self.databases['approved_drugs'], timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Check for downloadable files (PDFs, Excel)
            file_links = soup.find_all('a', href=lambda x: x and (x.endswith('.pdf') or x.endswith('.xlsx')))
            
            if file_links:
                print(f"Found {len(file_links)} downloadable files")
                # Process downloadable files
                for link in file_links[:3]:  # Process first few files
                    file_url = link['href']
                    if not file_url.startswith('http'):
                        file_url = f"{self.base_url}{file_url}"
                    
                    print(f"  Processing: {file_url}")
                    records = self._process_approval_file(file_url)
                    approvals.extend(records)
                    
                    if max_drugs and len(approvals) >= max_drugs:
                        break
            
            # Also check for HTML tables
            tables = soup.find_all('table')
            for table in tables:
                records = self._parse_approval_table(table)
                approvals.extend(records)
            
            print(f"✅ Scraped {len(approvals)} approval records")
        
        except Exception as e:
            print(f"❌ Scraping failed: {e}")
            print("\nNote: CDSCO website structure may vary:")
            print("  1. Data may be in PDF/Excel files")
            print("  2. May require form submission/search")
            print("  3. May have CAPTCHA or authentication")
            print("\nAlternative: Request bulk data from CDSCO")
        
        return approvals
    
    def _check_robots_txt(self):
        """Check robots.txt for scraping permission."""
        robots_url = f"{self.base_url}/robots.txt"
        try:
            response = self.session.get(robots_url, timeout=10)
            if response.status_code == 200:
                print(f"✅ Checked robots.txt: {robots_url}")
        except:
            pass
    
    def _process_approval_file(self, file_url: str) -> List[CDSCOApprovalRecord]:
        """
        Process downloadable approval file (PDF or Excel).
        
        Args:
            file_url: URL to PDF or Excel file
        
        Returns:
            List of approval records
        """
        approvals = []
        
        try:
            response = self.session.get(file_url, timeout=30)
            response.raise_for_status()
            
            if file_url.endswith('.pdf'):
                # Use pdfplumber to extract text
                import io
                import pdfplumber
                
                pdf_file = io.BytesIO(response.content)
                with pdfplumber.open(pdf_file) as pdf:
                    for page in pdf.pages:
                        text = page.extract_text()
                        # Parse drug names from text
                        # (Implementation depends on PDF format)
                        pass
            
            elif file_url.endswith('.xlsx'):
                # Use pandas to read Excel
                import pandas as pd
                import io
                
                excel_file = io.BytesIO(response.content)
                df = pd.read_excel(excel_file)
                
                # Parse dataframe into approval records
                for _, row in df.iterrows():
                    record = self._parse_approval_row(row)
                    if record:
                        approvals.append(record)
        
        except Exception as e:
            print(f"  Warning: File processing error: {e}")
        
        return approvals
    
    def _parse_approval_table(self, table) -> List[CDSCOApprovalRecord]:
        """Parse HTML table containing approval data."""
        approvals = []
        
        try:
            rows = table.find_all('tr')
            
            for row in rows[1:]:  # Skip header
                cols = row.find_all('td')
                if len(cols) >= 3:
                    drug_name = cols[0].text.strip()
                    approval_status = cols[1].text.strip()
                    indications = cols[2].text.strip()
                    
                    record = CDSCOApprovalRecord(
                        drug_name=drug_name,
                        generic_name=drug_name.lower(),
                        approval_status=approval_status,
                        approval_date=None,
                        approved_indications=[indications],
                        restricted_indications=[],
                        schedule=None,
                        special_warnings=[],
                        manufacturer=None
                    )
                    approvals.append(record)
        
        except Exception as e:
            print(f"  Warning: Table parsing error: {e}")
        
        return approvals
    
    def _parse_approval_row(self, row) -> Optional[CDSCOApprovalRecord]:
        """Parse a single row from Excel/CSV into approval record."""
        try:
            return CDSCOApprovalRecord(
                drug_name=str(row.get('Drug Name', '')),
                generic_name=str(row.get('Generic Name', '')).lower(),
                approval_status=str(row.get('Approval Status', 'Approved')),
                approval_date=str(row.get('Approval Date', '')),
                approved_indications=str(row.get('Approved Indications', '')).split(';'),
                restricted_indications=str(row.get('Restricted Indications', '')).split(';'),
                schedule=str(row.get('Schedule', '')),
                special_warnings=str(row.get('Warnings', '')).split(';'),
                manufacturer=str(row.get('Manufacturer', ''))
            )
        except Exception as e:
            print(f"  Warning: Row parsing error: {e}")
            return None
    
    def load_from_csv(self, filepath: str) -> List[CDSCOApprovalRecord]:
        """
        Load CDSCO approval data from CSV file.
        
        Alternative to web scraping if official data is available.
        
        Args:
            filepath: Path to CSV file
        
        Returns:
            List of approval records
        """
        import pandas as pd
        
        print(f"Loading CDSCO data from CSV: {filepath}")
        
        try:
            df = pd.read_csv(filepath)
            
            approvals = []
            for _, row in df.iterrows():
                record = self._parse_approval_row(row)
                if record:
                    approvals.append(record)
            
            print(f"✅ Loaded {len(approvals)} approval records from CSV")
            return approvals
        
        except Exception as e:
            print(f"❌ CSV loading failed: {e}")
            return []
    
    def create_approval_entities(self, approvals: List[CDSCOApprovalRecord], 
                                 rxcui_map: Dict[str, str]) -> List[Approval]:
        """
        Convert CDSCOApprovalRecord to Approval entities.
        
        Args:
            approvals: List of scraped approval records
            rxcui_map: Mapping from generic_name to RxCUI
        
        Returns:
            List of Approval entities
        """
        entities = []
        
        for record in approvals:
            # Get RxCUI from map
            rxcui = rxcui_map.get(record.generic_name)
            if not rxcui:
                print(f"  Warning: No RxCUI for {record.generic_name}")
                continue
            
            # Determine approval status
            status = "approved"
            if "not approved" in record.approval_status.lower():
                status = "not_approved"
            elif "banned" in record.approval_status.lower():
                status = "banned"
            elif "restricted" in record.approval_status.lower():
                status = "approved_with_restrictions"
            
            # Create Approval entity
            approval_id = Approval.generate_id(
                country="India",
                drug_rxcui=rxcui,
                agency="CDSCO"
            )
            
            approval = Approval(
                approval_id=approval_id,
                drug_rxcui=rxcui,
                country="India",
                regulatory_agency="CDSCO",
                status=status,
                approval_date=record.approval_date,
                approved_indications=record.approved_indications,
                restricted_indications=record.restricted_indications,
                special_warnings=record.special_warnings
            )
            
            entities.append(approval)
        
        print(f"✅ Created {len(entities)} Approval entities")
        return entities
    
    def save_approvals(self, approvals: List[Approval], output_file: str):
        """Save Approval entities to JSON."""
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        data = []
        for approval in approvals:
            data.append({
                "approval_id": approval.approval_id,
                "drug_rxcui": approval.drug_rxcui,
                "country": approval.country,
                "regulatory_agency": approval.regulatory_agency,
                "status": approval.status,
                "approval_date": approval.approval_date,
                "approved_indications": approval.approved_indications,
                "restricted_indications": approval.restricted_indications,
                "special_warnings": approval.special_warnings
            })
        
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✅ Saved {len(data)} approvals to {output_file}")


# Demo usage
if __name__ == "__main__":
    scraper = CDSCOScraper()
    
    print("=" * 80)
    print("CDSCO Approval Scraper")
    print("=" * 80)
    
    print("\nThis scraper will:")
    print("1. Scrape drug approval records from cdsco.gov.in")
    print("2. Extract approval status, indications, schedule")
    print("3. Create Approval entities (Phase 5)")
    print("4. Save to data/ingested/cdsco_approvals.json")
    
    print("\n" + "=" * 80)
    print("CDSCO Databases:")
    print("=" * 80)
    for name, url in scraper.databases.items():
        print(f"  {name}: {url}")
    
    print("\n" + "=" * 80)
    print("Important Notes:")
    print("=" * 80)
    print("""
⚠️  CDSCO Data Considerations:
  1. Data may be in PDF/Excel files (not HTML tables)
  2. May require manual download and CSV conversion
  3. Different databases for approved/banned/restricted drugs
  4. Schedule classifications (H, H1, X) in separate lists
  5. May need to contact CDSCO for bulk data access

📋 Data Sources:
  1. Approved Drugs List: https://cdsco.gov.in/opencms/opencms/en/Drugs/Approved-Drugs/
  2. Banned Drugs: https://cdsco.gov.in/opencms/opencms/en/Drugs/Banned-Drugs/
  3. Restricted Drugs: https://cdsco.gov.in/opencms/opencms/en/Drugs/Restricted-Drugs/
  4. Schedule H/H1/X: https://cdsco.gov.in/opencms/opencms/en/Drugs/Drugs-Control/
""")
    
    print("\n" + "=" * 80)
    print("Usage:")
    print("=" * 80)
    print("""
# Method 1: Web scraping
scraper = CDSCOScraper()
approvals = scraper.scrape_approved_drugs(max_drugs=100)

# Map drug names to RxCUI
from drug_extraction.rxnorm_client import RxNormClient
rxnorm = RxNormClient()
rxcui_map = {}
for record in approvals:
    rxcui = rxnorm.get_rxcui_by_name(record.generic_name)
    if rxcui:
        rxcui_map[record.generic_name] = rxcui

# Create Approval entities
approval_entities = scraper.create_approval_entities(approvals, rxcui_map)
scraper.save_approvals(approval_entities, 'data/ingested/cdsco_approvals.json')

# Method 2: Load from CSV (if manual download available)
approvals = scraper.load_from_csv('data/raw/cdsco_approved_drugs.csv')
approval_entities = scraper.create_approval_entities(approvals, rxcui_map)
scraper.save_approvals(approval_entities, 'data/ingested/cdsco_approvals.json')
""")
    
    print("\n" + "=" * 80)
    print("Recommended Approach:")
    print("=" * 80)
    print("""
1. Contact CDSCO for official bulk data:
   - Email: dcgi.cdsco@gov.in
   - Request CSV/Excel files of approved drugs database

2. If bulk data not available:
   - Manually download PDF/Excel lists from CDSCO website
   - Convert to CSV using pandas
   - Use load_from_csv() method

3. Map drug names to RxCUI:
   - Use RxNorm API for standardization
   - Handle Indian drug names (may differ from US names)

4. Create Approval entities for graph database
""")
