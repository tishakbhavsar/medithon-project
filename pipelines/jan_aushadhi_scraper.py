"""
Jan Aushadhi Price Scraper
===========================

Scrapes real drug prices from Jan Aushadhi Kendras website.

Data source: https://janaushadhi.gov.in/
Expected: 1,500+ generic medicines with MRP

Note: Scraping must respect website terms of service and robots.txt
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import time
from typing import List, Dict, Optional
from dataclasses import dataclass

# Optional dependencies for web scraping
try:
    import requests
    from bs4 import BeautifulSoup
    SCRAPING_AVAILABLE = True
except ImportError:
    SCRAPING_AVAILABLE = False

# Import Phase 4c price entities
from phase4_clinical_guidelines.pricing.jan_aushadhi_prices import DrugPrice


@dataclass
class JanAushadhiProduct:
    """Raw product data from Jan Aushadhi website."""
    product_name: str
    generic_name: str
    dosage_form: str
    strength: str
    pack_size: int  # Number of units
    mrp: float  # Maximum Retail Price
    jan_aushadhi_price: float
    manufacturer: Optional[str] = None


class JanAushadhiScraper:
    """
    Scraper for Jan Aushadhi Kendra prices.
    
    Scrapes product catalog from janaushadhi.gov.in
    """
    
    def __init__(self):
        """Initialize scraper."""
        if not SCRAPING_AVAILABLE:
            print("Warning: requests/bs4 not available. Web scraping disabled.")
            print("Only CSV loading is supported.")
            
        self.base_url = "https://janaushadhi.gov.in"
        self.product_list_url = f"{self.base_url}/productlist.aspx"
        
        if SCRAPING_AVAILABLE:
            self.session = requests.Session()
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
        else:
            self.session = None
    
    def scrape_product_catalog(self, max_products: Optional[int] = None) -> List[JanAushadhiProduct]:
        """
        Scrape Jan Aushadhi product catalog.
        
        Args:
            max_products: Maximum products to scrape (None = all)
        
        Returns:
            List of JanAushadhiProduct objects
        """
        if not SCRAPING_AVAILABLE:
            print("❌ Web scraping not available (missing: requests, beautifulsoup4)")
            print("Use load_from_csv() instead")
            return []
            
        print("Scraping Jan Aushadhi product catalog...")
        print(f"URL: {self.product_list_url}")
        
        products = []
        
        try:
            # Check robots.txt compliance
            self._check_robots_txt()
            
            # NOTE: Actual scraping implementation depends on website structure
            # This is a template - adapt based on actual HTML structure
            
            response = self.session.get(self.product_list_url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find product tables/listings (adapt to actual structure)
            product_elements = soup.find_all('div', class_='product-item')  # Example selector
            
            print(f"Found {len(product_elements)} product elements")
            
            for i, element in enumerate(product_elements):
                if max_products and i >= max_products:
                    break
                
                try:
                    product = self._parse_product_element(element)
                    if product:
                        products.append(product)
                except Exception as e:
                    print(f"Warning: Failed to parse product {i}: {e}")
                
                # Rate limiting
                time.sleep(0.5)
            
            print(f"✅ Scraped {len(products)} products")
        
        except Exception as e:
            print(f"❌ Scraping failed: {e}")
            print("\nNote: Jan Aushadhi website may require:")
            print("  1. Authentication/session management")
            print("  2. Handling JavaScript-rendered content")
            print("  3. Respecting rate limits")
            print("\nAlternative: Use official Jan Aushadhi API (if available)")
        
        return products
    
    def _check_robots_txt(self):
        """Check robots.txt for scraping permission."""
        robots_url = f"{self.base_url}/robots.txt"
        try:
            response = self.session.get(robots_url, timeout=10)
            if response.status_code == 200:
                print(f"✅ Checked robots.txt: {robots_url}")
                # Parse robots.txt and check if scraping is allowed
                # (Implement proper robots.txt parser)
        except:
            pass
    
    def _parse_product_element(self, element) -> Optional[JanAushadhiProduct]:
        """
        Parse individual product element from HTML.
        
        NOTE: This is a template - adapt to actual HTML structure.
        """
        try:
            # Example parsing (adjust selectors based on actual HTML)
            product_name = element.find('span', class_='product-name').text.strip()
            generic_name = element.find('span', class_='generic-name').text.strip()
            dosage_form = element.find('span', class_='dosage-form').text.strip()
            strength = element.find('span', class_='strength').text.strip()
            
            pack_size_text = element.find('span', class_='pack-size').text.strip()
            pack_size = int(re.search(r'\d+', pack_size_text).group())
            
            mrp_text = element.find('span', class_='mrp').text.strip()
            mrp = float(re.search(r'[\d.]+', mrp_text).group())
            
            price_text = element.find('span', class_='jan-aushadhi-price').text.strip()
            jan_aushadhi_price = float(re.search(r'[\d.]+', price_text).group())
            
            return JanAushadhiProduct(
                product_name=product_name,
                generic_name=generic_name.lower(),
                dosage_form=dosage_form.lower(),
                strength=strength,
                pack_size=pack_size,
                mrp=mrp,
                jan_aushadhi_price=jan_aushadhi_price
            )
        except Exception as e:
            print(f"Warning: Parse error: {e}")
            return None
    
    def load_from_csv(self, filepath: str) -> List[JanAushadhiProduct]:
        """
        Load Jan Aushadhi data from CSV file.
        
        Alternative to web scraping if official data is available as download.
        
        Args:
            filepath: Path to CSV file
        
        Returns:
            List of products
        """
        import pandas as pd
        
        print(f"Loading Jan Aushadhi data from CSV: {filepath}")
        
        try:
            df = pd.read_csv(filepath)
            
            products = []
            for _, row in df.iterrows():
                product = JanAushadhiProduct(
                    product_name=str(row.get('Product Name', '')),
                    generic_name=str(row.get('Generic Name', '')).lower(),
                    dosage_form=str(row.get('Dosage Form', 'tablet')).lower(),
                    strength=str(row.get('Strength', '')),
                    pack_size=int(row.get('Pack Size', 10)),
                    mrp=float(row.get('MRP', 0)),
                    jan_aushadhi_price=float(row.get('Jan Aushadhi Price', 0)),
                    manufacturer=str(row.get('Manufacturer', ''))
                )
                products.append(product)
            
            print(f"✅ Loaded {len(products)} products from CSV")
            return products
        
        except Exception as e:
            print(f"❌ CSV loading failed: {e}")
            return []
    
    def create_price_entities(self, products: List[JanAushadhiProduct]) -> List[DrugPrice]:
        """
        Convert JanAushadhiProduct to DrugPrice entities.
        
        Args:
            products: List of scraped products
        
        Returns:
            List of DrugPrice entities
        """
        from datetime import datetime
        
        prices = []
        current_date = datetime.now().strftime("%Y-%m-%d")
        
        for product in products:
            price_per_unit = product.jan_aushadhi_price / product.pack_size
            
            price = DrugPrice(
                inn_name=product.generic_name,
                dosage_form=product.dosage_form,
                strength=product.strength,
                price_inr=product.jan_aushadhi_price,
                quantity=product.pack_size,
                price_per_unit=price_per_unit,
                source="Jan Aushadhi",
                source_date=current_date,
                mrp_inr=product.mrp
            )
            prices.append(price)
        
        print(f"✅ Created {len(prices)} DrugPrice entities")
        return prices
    
    def save_prices(self, prices: List[DrugPrice], output_file: str):
        """Save DrugPrice entities to JSON."""
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        data = []
        for price in prices:
            data.append({
                "inn_name": price.inn_name,
                "dosage_form": price.dosage_form,
                "strength": price.strength,
                "price_inr": price.price_inr,
                "quantity": price.quantity,
                "price_per_unit": price.price_per_unit,
                "source": price.source,
                "source_date": price.source_date,
                "mrp_inr": price.mrp_inr
            })
        
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✅ Saved {len(data)} prices to {output_file}")


# Demo usage
if __name__ == "__main__":
    scraper = JanAushadhiScraper()
    
    print("=" * 80)
    print("Jan Aushadhi Price Scraper")
    print("=" * 80)
    
    print("\nThis scraper will:")
    print("1. Scrape product catalog from janaushadhi.gov.in")
    print("2. Extract drug names, prices, pack sizes")
    print("3. Create DrugPrice entities (Phase 4c)")
    print("4. Save to data/ingested/jan_aushadhi_prices.json")
    
    print("\n" + "=" * 80)
    print("Data Source:")
    print("=" * 80)
    print(f"  URL: {scraper.base_url}")
    print(f"  Products: {scraper.product_list_url}")
    
    print("\n" + "=" * 80)
    print("Important Notes:")
    print("=" * 80)
    print("""
⚠️  Web Scraping Considerations:
  1. Check robots.txt for scraping permission
  2. Respect rate limits (add delays between requests)
  3. Comply with Jan Aushadhi terms of service
  4. Consider using official API if available
  5. Handle dynamic content (JavaScript rendering)

Alternative: Official Data Download
  If Jan Aushadhi provides downloadable price lists (CSV/Excel),
  use load_from_csv() method instead of scraping.
""")
    
    print("\n" + "=" * 80)
    print("Usage:")
    print("=" * 80)
    print("""
# Method 1: Web scraping
scraper = JanAushadhiScraper()
products = scraper.scrape_product_catalog(max_products=100)
prices = scraper.create_price_entities(products)
scraper.save_prices(prices, 'data/ingested/jan_aushadhi_prices.json')

# Method 2: Load from CSV (if official download available)
products = scraper.load_from_csv('data/raw/jan_aushadhi_pricelist.csv')
prices = scraper.create_price_entities(products)
scraper.save_prices(prices, 'data/ingested/jan_aushadhi_prices.json')
""")
    
    print("\n" + "=" * 80)
    print("Data Availability:")
    print("=" * 80)
    print("""
Check for official data sources:
1. Jan Aushadhi portal: https://janaushadhi.gov.in/
2. NPPA price lists: https://www.nppaindia.nic.in/
3. State pharmaceutical bulletins
4. Contact Jan Aushadhi helpdesk for bulk data access
""")
