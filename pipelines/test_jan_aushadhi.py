"""
Test Jan Aushadhi Price Scraper
=================================

Tests complete Jan Aushadhi price ingestion workflow.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.jan_aushadhi_scraper import JanAushadhiScraper


def test_jan_aushadhi_scraper():
    """Test Jan Aushadhi price scraper with sample CSV."""
    
    print("=" * 80)
    print("Jan Aushadhi Price Scraper - Complete Test")
    print("=" * 80)
    
    scraper = JanAushadhiScraper()
    
    # Test 1: Load from CSV
    print("\n" + "=" * 80)
    print("TEST 1: Load Sample CSV File")
    print("=" * 80)
    
    csv_file = "data/raw/jan_aushadhi_sample.csv"
    products = scraper.load_from_csv(csv_file)
    
    print(f"\n✅ Loaded {len(products)} products from CSV")
    
    print("\nFirst 5 products:")
    for i, product in enumerate(products[:5], 1):
        print(f"\n  {i}. {product.product_name} ({product.generic_name})")
        print(f"     Form: {product.dosage_form}, Strength: {product.strength}")
        print(f"     Pack: {product.pack_size} units")
        print(f"     MRP: ₹{product.mrp:.2f}")
        print(f"     Jan Aushadhi Price: ₹{product.jan_aushadhi_price:.2f}")
        print(f"     Savings: ₹{product.mrp - product.jan_aushadhi_price:.2f} ({((product.mrp - product.jan_aushadhi_price)/product.mrp * 100):.1f}% off)")
    
    # Test 2: Create DrugPrice entities
    print("\n" + "=" * 80)
    print("TEST 2: Create DrugPrice Entities")
    print("=" * 80)
    
    prices = scraper.create_price_entities(products)
    
    print(f"\n✅ Created {len(prices)} DrugPrice entities")
    
    print("\nFirst 5 price entities:")
    for i, price in enumerate(prices[:5], 1):
        print(f"\n  {i}. {price.inn_name.title()}")
        print(f"     Form: {price.dosage_form}, Strength: {price.strength}")
        print(f"     Price: ₹{price.price_inr:.2f} for {price.quantity} units")
        print(f"     Per Unit: ₹{price.price_per_unit:.2f}")
        print(f"     MRP: ₹{price.mrp_inr:.2f}")
        print(f"     Source: {price.source}, Date: {price.source_date}")
    
    # Test 3: Save to JSON
    print("\n" + "=" * 80)
    print("TEST 3: Save to JSON")
    print("=" * 80)
    
    output_file = "data/ingested/jan_aushadhi_test.json"
    scraper.save_prices(prices, output_file)
    
    # Check file size
    file_size = os.path.getsize(output_file)
    print(f"✅ File created: {output_file} ({file_size} bytes)")
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"""
  Total products loaded: {len(products)}
  Total prices created: {len(prices)}
  Output file: {output_file}
  
  Average savings: {sum(p.mrp - p.jan_aushadhi_price for p in products) / len(products):.2f} INR per pack
  Average discount: {sum((p.mrp - p.jan_aushadhi_price) / p.mrp * 100 for p in products) / len(products):.1f}%
""")
    
    # Next steps
    print("=" * 80)
    print("NEXT STEPS")
    print("=" * 80)
    print("""
1. For real data, download from:
   - Jan Aushadhi portal: https://janaushadhi.gov.in/
   - NPPA price lists: https://www.nppaindia.nic.in/
   
2. Run full ingestion:
   scraper = JanAushadhiScraper()
   products = scraper.load_from_csv('data/raw/jan_aushadhi_full.csv')
   prices = scraper.create_price_entities(products)
   scraper.save_prices(prices, 'data/ingested/jan_aushadhi_prices.json')
   
3. Expected: 1,500+ generic medicines with prices
""")
    
    print("\n✅ All tests completed successfully!")


if __name__ == "__main__":
    test_jan_aushadhi_scraper()
