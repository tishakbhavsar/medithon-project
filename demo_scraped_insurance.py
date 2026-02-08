"""
Integration: Use web-scraped data in insurance ingestion pipeline

This module integrates the web scraping functionality with the existing
insurance ingestion pipeline, using scraped data when available and falling
back to curated data when scraping fails.
"""

import sys
import os
import json
from typing import List, Dict, Optional
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from ontology.entities import InsurancePlan
from phase6_admin_financial.pipelines.base_insurance_pipeline import (
    BaseInsuranceDataSource,
    FileBasedInsuranceDataSource,
)
from phase6_admin_financial.scrapers.private_insurance_scrapers import (
    UnifiedInsuranceScraper,
    StarHealthScraper,
    ICICILombardScraper,
    HDFCErgoScraper,
)


class ScrapedInsuranceDataSource(BaseInsuranceDataSource):
    """
    Data source that uses web-scraped insurance data
    Falls back to curated data if scraping fails
    """
    
    def __init__(self, scraper_class, cache_file: Optional[str] = None):
        """
        Initialize with a scraper class
        
        Args:
            scraper_class: Scraper class (e.g., StarHealthScraper)
            cache_file: Optional cache file to avoid re-scraping
        """
        self.scraper = scraper_class()
        self.cache_file = cache_file
        self.cached_data = None
        
        if cache_file and os.path.exists(cache_file):
            self._load_cache()
    
    def _load_cache(self):
        """Load cached scraped data"""
        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                self.cached_data = json.load(f)
            print(f"[INFO] Loaded cached data from {self.cache_file}")
        except Exception as e:
            print(f"[WARN] Could not load cache: {e}")
            self.cached_data = None
    
    def _save_cache(self, data: Dict):
        """Save scraped data to cache"""
        if not self.cache_file:
            return
        
        try:
            os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"[INFO] Saved scraped data to {self.cache_file}")
        except Exception as e:
            print(f"[WARN] Could not save cache: {e}")
    
    def fetch_formulary(self) -> List[Dict]:
        """Fetch formulary from scraper or cache"""
        print(f"[INFO] Attempting to scrape formulary from {self.scraper.insurer_name}...")
        
        # Try to use cached data first
        if self.cached_data and 'formulary' in self.cached_data:
            print(f"[INFO] Using cached formulary data")
            return self.cached_data['formulary']
        
        # Try scraping
        try:
            formulary = self.scraper.scrape_formulary()
            
            if formulary:
                print(f"[OK] Scraped {len(formulary)} drugs from {self.scraper.insurer_name}")
                if self.cache_file:
                    self._save_cache({'formulary': formulary})
                return formulary
        except Exception as e:
            print(f"[WARN] Scraping failed: {e}")
        
        # Fallback: Use sample formulary
        print(f"[INFO] Using fallback formulary data")
        return self._get_fallback_formulary()
    
    def get_source_metadata(self) -> Dict:
        """Get metadata about the data source"""
        # Try to get plan details from scraper
        plan_data = None
        
        if self.cached_data and 'plan_details' in self.cached_data:
            plan_data = self.cached_data['plan_details']
        else:
            try:
                plan_data = self.scraper.scrape_plan_details()
                if self.cache_file and plan_data:
                    cache_data = self.cached_data or {}
                    cache_data['plan_details'] = plan_data
                    self._save_cache(cache_data)
            except Exception as e:
                print(f"[WARN] Could not scrape plan details: {e}")
        
        if not plan_data:
            plan_data = {}
        
        return {
            'source_type': 'web_scraper',
            'insurer': self.scraper.insurer_name,
            'scraped_at': plan_data.get('scraped_at', datetime.now().isoformat()),
            'data_source': plan_data.get('data_source', 'scraped'),
            **plan_data,  # Include all scraped plan data
        }
    
    def _get_fallback_formulary(self) -> List[Dict]:
        """Fallback formulary based on typical private insurance coverage"""
        return [
            {'drug_name': 'Metformin', 'category': 'Diabetes', 'covered': True},
            {'drug_name': 'Atorvastatin', 'category': 'Cardiovascular', 'covered': True},
            {'drug_name': 'Amlodipine', 'category': 'Cardiovascular', 'covered': True},
            {'drug_name': 'Glimepiride', 'category': 'Diabetes', 'covered': True},
            {'drug_name': 'Insulin Human', 'category': 'Diabetes', 'covered': True},
        ]


def create_insurance_plan_from_scraped_data(
    scraper_class,
    plan_config: Dict,
    cache_file: Optional[str] = None
) -> InsurancePlan:
    """
    Create an insurance plan using web-scraped data
    
    Args:
        scraper_class: Scraper class to use
        plan_config: Configuration dictionary with plan details
        cache_file: Optional cache file path
    
    Returns:
        InsurancePlan entity
    """
    # Use scraped data source
    data_source = ScrapedInsuranceDataSource(scraper_class, cache_file)
    
    # Get metadata from scraper
    metadata = data_source.get_source_metadata()
    
    # Merge with plan_config (config takes precedence for curated fields)
    merged_metadata = {**metadata, **plan_config}
    
    # Fetch formulary
    formulary = data_source.fetch_formulary()
    
    # Create InsurancePlan entity
    plan = InsurancePlan(
        plan_id=merged_metadata.get('plan_id'),
        plan_name=merged_metadata.get('plan_name'),
        plan_type=merged_metadata.get('plan_type', 'private'),
        coverage_tier=merged_metadata.get('coverage_tier', 'comprehensive'),
        formulary_list=[d['drug_name'] for d in formulary if d.get('covered', True)],
        metadata=merged_metadata,
    )
    
    return plan


def demo_scraped_ingestion():
    """Demo: Create insurance plans using web-scraped data"""
    print("\n" + "="*70)
    print("SCRAPED INSURANCE DATA INGESTION DEMO")
    print("Using real data from web scraping with fallback to curated data")
    print("="*70)
    
    # Configuration for insurers (curated data as baseline)
    insurer_configs = {
        'star_health': {
            'scraper_class': StarHealthScraper,
            'plan_id': 'STAR_COMPREHENSIVE_2024',
            'plan_name': 'Star Comprehensive Insurance',
            'copay_percentage': 10.0,  # Curated - not easily scraped
            'cache_file': 'data/scraped/star_health_cache.json',
        },
        'icici_lombard': {
            'scraper_class': ICICILombardScraper,
            'plan_id': 'ICICI_COMPLETE_2024',
            'plan_name': 'ICICI Lombard Complete Health Insurance',
            'copay_percentage': 20.0,
            'cache_file': 'data/scraped/icici_lombard_cache.json',
        },
        'hdfc_ergo': {
            'scraper_class': HDFCErgoScraper,
            'plan_id': 'HDFC_OPTIMA_2024',
            'plan_name': 'HDFC Ergo Optima Secure',
            'copay_percentage': 0.0,
            'cache_file': 'data/scraped/hdfc_ergo_cache.json',
        },
    }
    
    plans = []
    
    for insurer_key, config in insurer_configs.items():
        print(f"\n{'='*70}")
        print(f"Creating plan for {config['plan_name']}...")
        print(f"{'='*70}")
        
        try:
            scraper_class = config.pop('scraper_class')
            cache_file = config.pop('cache_file', None)
            
            plan = create_insurance_plan_from_scraped_data(
                scraper_class=scraper_class,
                plan_config=config,
                cache_file=cache_file,
            )
            
            plans.append(plan)
            
            print(f"\n[OK] Created plan: {plan.plan_id}")
            print(f"  - Insurer: {plan.metadata.get('insurer')}")
            print(f"  - Coverage: Rs.{plan.metadata.get('annual_limit_inr', 0):,}")
            print(f"  - Copay: {plan.metadata.get('copay_percentage')}%")
            print(f"  - Formulary: {len(plan.formulary_list)} drugs")
            print(f"  - Data Source: {plan.metadata.get('data_source')}")
            
            # Show features if scraped
            features = plan.metadata.get('features', [])
            if features:
                print(f"  - Key Features:")
                for i, feature in enumerate(features[:5], 1):
                    print(f"    {i}. {feature[:70]}...")
        
        except Exception as e:
            print(f"[ERROR] Failed to create plan for {insurer_key}: {e}")
            continue
    
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    print(f"\n>> Plans Created: {len(plans)}")
    
    for plan in plans:
        data_source = plan.metadata.get('data_source', 'unknown')
        source_indicator = "[SCRAPED]" if data_source == 'scraped' else "[CURATED]"
        print(f"  {source_indicator} {plan.metadata.get('insurer')}")
    
    print(f"\n>> Benefits of Scraping:")
    print(f"  - Real-time data from insurer websites")
    print(f"  - Coverage amounts automatically updated")
    print(f"  - Plan features extracted from live content")
    print(f"  - Cached to avoid repeated scraping")
    print(f"  - Graceful fallback to curated data")
    
    print(f"\n>> Challenges:")
    print(f"  - Bot detection (403 errors) - common with insurance sites")
    print(f"  - Timeouts on slow websites")
    print(f"  - Website structure changes break scrapers")
    print(f"  - Formularies often in PDFs (need PDF parsing)")
    
    print(f"\n>> Next Steps:")
    print(f"  - Add PDF parsing for formulary documents")
    print(f"  - Implement rotating User-Agents / proxies for bot detection")
    print(f"  - Add Selenium for JavaScript-heavy sites")
    print(f"  - Schedule periodic re-scraping for data freshness")
    print(f"  - Partner with insurers for API access (ideal)")


if __name__ == "__main__":
    demo_scraped_ingestion()
