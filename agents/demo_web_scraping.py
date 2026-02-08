"""
Demo web scraping functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ingestion.web_scraper import MedicalWebScraper, CDSCOScraper, JanAushadhiScraper, InsuranceFormularyScraper


def demo_cdsco_scraping():
    """Demo CDSCO scraping"""
    print("\n" + "="*70)
    print("  DEMO: CDSCO Website Scraping")
    print("="*70)
    
    scraper = CDSCOScraper()
    
    print("\nNote: These are example scraping calls.")
    print("Actual data availability depends on website structure.")
    print("\n1. Scraping drug approvals...")
    approvals = scraper.scrape_drug_approvals()
    print(f"   Result: {len(approvals)} records")
    
    print("\n2. Scraping drug schedules...")
    schedules = scraper.scrape_drug_schedules()
    print(f"   Result: {sum(len(v) for v in schedules.values())} schedule entries")
    
    print("\n3. Scraping manufacturer info...")
    manufacturers = scraper.scrape_manufacturer_info()
    print(f"   Result: {len(manufacturers)} manufacturers")
    
    return {
        'approvals': approvals,
        'schedules': schedules,
        'manufacturers': manufacturers
    }


def demo_jan_aushadhi_scraping():
    """Demo Jan Aushadhi scraping"""
    print("\n" + "="*70)
    print("  DEMO: Jan Aushadhi Portal Scraping")
    print("="*70)
    
    scraper = JanAushadhiScraper()
    
    print("\n1. Scraping price list...")
    prices = scraper.scrape_price_list()
    print(f"   Result: {len(prices)} price records")
    
    if prices:
        print("\n   Sample price records:")
        for price in prices[:3]:
            print(f"   - {price}")
    
    print("\n2. Scraping store locations...")
    stores = scraper.scrape_store_locations()
    print(f"   Result: {len(stores)} stores")
    
    return {
        'prices': prices,
        'stores': stores
    }


def demo_insurance_scraping():
    """Demo insurance formulary scraping"""
    print("\n" + "="*70)
    print("  DEMO: Insurance Formulary Scraping")
    print("="*70)
    
    companies = [
        {'name': 'HDFC Ergo', 'url': 'https://www.hdfcergo.com'},
        {'name': 'ICICI Lombard', 'url': 'https://www.icicilombard.com'},
    ]
    
    results = {}
    
    for company in companies:
        print(f"\nScraping {company['name']}...")
        scraper = InsuranceFormularyScraper(company['name'], company['url'])
        
        # Find PDFs
        pdfs = scraper.find_formulary_pdfs()
        results[company['name']] = {
            'pdfs_found': len(pdfs),
            'pdfs': pdfs[:2]  # Show first 2
        }
        
        if pdfs:
            print(f"   Found {len(pdfs)} PDF(s)")
            for pdf in pdfs[:2]:
                print(f"   - {pdf['title']}")
                print(f"     URL: {pdf['url'][:60]}...")
    
    return results


def main():
    """Run all scraping demos"""
    print("="*70)
    print("  WEB SCRAPING DEMONSTRATION")
    print("  Testing scraper functionality")
    print("="*70)
    
    print("\n⚠️  NOTE: Actual data retrieved depends on website availability")
    print("    and structure. Some sites may block scraping or have changed.")
    
    all_results = {}
    
    # Demo CDSCO
    try:
        all_results['cdsco'] = demo_cdsco_scraping()
    except Exception as e:
        print(f"\n✗ CDSCO scraping failed: {e}")
        all_results['cdsco'] = {'error': str(e)}
    
    # Demo Jan Aushadhi
    try:
        all_results['jan_aushadhi'] = demo_jan_aushadhi_scraping()
    except Exception as e:
        print(f"\n✗ Jan Aushadhi scraping failed: {e}")
        all_results['jan_aushadhi'] = {'error': str(e)}
    
    # Demo Insurance
    try:
        all_results['insurance'] = demo_insurance_scraping()
    except Exception as e:
        print(f"\n✗ Insurance scraping failed: {e}")
        all_results['insurance'] = {'error': str(e)}
    
    # Summary
    print("\n" + "="*70)
    print("  SCRAPING DEMO SUMMARY")
    print("="*70)
    
    if 'cdsco' in all_results and 'error' not in all_results['cdsco']:
        cdsco = all_results['cdsco']
        print(f"\nCDSCO:")
        print(f"  Approvals: {len(cdsco.get('approvals', []))}")
        print(f"  Schedules: {sum(len(v) for v in cdsco.get('schedules', {}).values())}")
        print(f"  Manufacturers: {len(cdsco.get('manufacturers', []))}")
    
    if 'jan_aushadhi' in all_results and 'error' not in all_results['jan_aushadhi']:
        ja = all_results['jan_aushadhi']
        print(f"\nJan Aushadhi:")
        print(f"  Prices: {len(ja.get('prices', []))}")
        print(f"  Stores: {len(ja.get('stores', []))}")
    
    if 'insurance' in all_results and 'error' not in all_results['insurance']:
        ins = all_results['insurance']
        print(f"\nInsurance:")
        for company, data in ins.items():
            print(f"  {company}: {data.get('pdfs_found', 0)} PDFs found")
    
    print("\n" + "="*70)
    print("✓ Demo complete!")
    print("\nTo scrape and ingest data:")
    print("  python agents/ingestion/web_ingestor.py --scrape")
    print("="*70)


if __name__ == "__main__":
    main()
