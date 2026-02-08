"""
Complete Pipeline: Web Scraping -> PDF Download -> Parsing -> Database Storage

This demo shows the full end-to-end pipeline:
1. Scrape insurance company websites
2. Find and download PDF documents
3. Parse PDFs to extract formulary data
4. Store everything in SQLite database
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

from phase6_admin_financial.database.insurance_database import InsuranceDatabase
from phase6_admin_financial.scrapers.private_insurance_scrapers import (
    HDFCErgoScraper, ICICILombardScraper, StarHealthScraper
)
from phase6_admin_financial.scrapers.real_pdf_scraper import RealPDFScraper
from phase6_admin_financial.scrapers.pdf_formulary_parser import PDFFormularyParser
import time
from datetime import datetime

print("\n" + "="*80)
print("COMPLETE INSURANCE DATA PIPELINE WITH DATABASE")
print("Scrape -> Download PDFs -> Parse -> Store in DB")
print("="*80)

# Initialize components
print("\n>> Initializing components...")
db = InsuranceDatabase("data/insurance_data.db")
print("  [OK] Database initialized")

pdf_scraper = RealPDFScraper()
print("  [OK] PDF scraper initialized")

pdf_parser = PDFFormularyParser()
print("  [OK] PDF parser initialized")

# Step 1: Scrape insurance company websites
print("\n" + "="*80)
print("STEP 1: WEB SCRAPING INSURANCE PLANS")
print("="*80)

insurers_to_scrape = [
    ('HDFC Ergo', HDFCErgoScraper()),
    ('ICICI Lombard', ICICILombardScraper()),
    ('Star Health', StarHealthScraper()),
]

scraped_plans = []
for insurer_name, scraper in insurers_to_scrape:
    print(f"\n>> Scraping {insurer_name}...")
    start_time = time.time()
    
    try:
        plan_data = scraper.scrape_plan_details()
        duration = time.time() - start_time
        
        if plan_data:
            # Add insurer name
            plan_data['insurer_name'] = insurer_name
            
            # Insert into database
            plan_id = db.insert_insurance_plan(plan_data)
            plan_data['id'] = plan_id
            scraped_plans.append(plan_data)
            
            print(f"  [SUCCESS] Plan ID: {plan_id}")
            print(f"  Coverage: Rs.{plan_data.get('annual_limit_inr', 0):,}")
            print(f"  Source: {plan_data.get('data_source', 'unknown')}")
            
            # Log success
            db.log_scraping_attempt({
                'insurer_name': insurer_name,
                'url': scraper.base_url,
                'status': 'success',
                'status_code': 200,
                'data_extracted': {
                    'coverage': plan_data.get('annual_limit_inr'),
                    'features': len(plan_data.get('features', []))
                },
                'duration_seconds': duration
            })
        else:
            print(f"  [FAILED] No data retrieved")
            db.log_scraping_attempt({
                'insurer_name': insurer_name,
                'url': scraper.base_url,
                'status': 'failed',
                'error_message': 'No data retrieved',
                'duration_seconds': duration
            })
    
    except Exception as e:
        duration = time.time() - start_time
        print(f"  [ERROR] {str(e)}")
        db.log_scraping_attempt({
            'insurer_name': insurer_name,
            'url': scraper.base_url,
            'status': 'failed',
            'error_message': str(e),
            'duration_seconds': duration
        })
    
    time.sleep(2)  # Be polite

print(f"\n>> Scraped {len(scraped_plans)} plans successfully")

# Step 2: Find and download PDF documents
print("\n" + "="*80)
print("STEP 2: FINDING AND DOWNLOADING PDF DOCUMENTS")
print("="*80)

pdf_urls_to_try = [
    # HDFC Ergo
    {
        'insurer': 'HDFC Ergo',
        'url': 'https://www.hdfcergo.com/health-insurance/optima-secure',
    },
    # Star Health
    {
        'insurer': 'Star Health',
        'url': 'https://www.starhealth.in/health-insurance/comprehensive',
    },
    # ICICI Lombard
    {
        'insurer': 'ICICI Lombard',
        'url': 'https://www.icicilombard.com/health-insurance/complete-health-insurance',
    },
]

downloaded_pdfs = []
for config in pdf_urls_to_try:
    insurer = config['insurer']
    url = config['url']
    
    print(f"\n>> Searching for PDFs: {insurer}")
    
    # Find PDFs on page
    pdfs = pdf_scraper.find_pdfs_on_page(url)
    
    if pdfs:
        print(f"  [FOUND] {len(pdfs)} PDFs")
        
        # Download first formulary PDF (if found)
        for pdf_info in pdfs:
            if pdf_info['type'] == 'formulary':
                print(f"\n  >> Downloading formulary PDF...")
                
                result = pdf_scraper.download_pdf(
                    pdf_info['url'], 
                    insurer, 
                    'formulary'
                )
                
                if result:
                    # Find plan in database
                    plan = db.get_plan_by_name(insurer, scraped_plans[0]['plan_name']) if scraped_plans else None
                    
                    if plan:
                        result['plan_id'] = plan['id']
                    
                    # Insert into database
                    pdf_id = db.insert_pdf_document(result)
                    result['id'] = pdf_id
                    downloaded_pdfs.append(result)
                    
                    print(f"  [SUCCESS] PDF ID: {pdf_id}")
                
                break  # Only download one per insurer for now
    else:
        print(f"  [NOT FOUND] No formulary PDFs on page")
    
    time.sleep(2)  # Be polite

print(f"\n>> Downloaded {len(downloaded_pdfs)} PDFs successfully")

# Step 3: Parse PDF documents
print("\n" + "="*80)
print("STEP 3: PARSING PDF DOCUMENTS")
print("="*80)

for pdf_record in downloaded_pdfs:
    pdf_id = pdf_record['id']
    pdf_path = pdf_record['pdf_local_path']
    plan_id = pdf_record.get('plan_id')
    
    print(f"\n>> Parsing PDF ID: {pdf_id}")
    print(f"  Path: {pdf_path}")
    
    try:
        # Parse PDF
        drugs = pdf_parser.parse_formulary_from_pdf(pdf_path, use_ocr=False)
        
        if drugs:
            print(f"  [SUCCESS] Extracted {len(drugs)} drugs")
            
            # Update PDF status
            db.update_pdf_parse_status(
                pdf_id, 
                'parsed', 
                'pdfplumber', 
                len(drugs)
            )
            
            # Insert drugs into database
            if plan_id:
                db.insert_formulary_drugs(drugs, pdf_id, plan_id)
                print(f"  [OK] Inserted into database")
            
            # Show sample
            print(f"\n  Sample drugs:")
            for i, drug in enumerate(drugs[:5], 1):
                tier = drug.get('tier', '?')
                pa = 'PA' if drug.get('prior_auth') else 'No PA'
                print(f"    {i}. {drug['drug_name']} ({drug.get('category', 'Unknown')}) - Tier {tier}, {pa}")
        
        else:
            print(f"  [FAILED] No drugs extracted")
            db.update_pdf_parse_status(pdf_id, 'failed', 'pdfplumber', 0)
    
    except Exception as e:
        print(f"  [ERROR] {str(e)}")
        db.update_pdf_parse_status(pdf_id, 'failed', 'error', 0)

# Step 4: Database statistics and queries
print("\n" + "="*80)
print("STEP 4: DATABASE STATISTICS")
print("="*80)

stats = db.get_statistics()

print("\n>> Overall Statistics:")
print(f"  Insurance Plans: {stats.get('total_plans', 0)}")
print(f"    - Scraped: {stats.get('scraped_plans', 0)}")
print(f"    - Curated: {stats.get('curated_plans', 0)}")
print(f"  PDF Documents: {stats.get('total_pdfs', 0)}")
print(f"    - Downloaded: {stats.get('pdfs_downloaded', 0)}")
print(f"    - Parsed: {stats.get('pdfs_parsed', 0)}")
print(f"    - Failed: {stats.get('pdfs_failed', 0)}")
print(f"  Formulary Drugs: {stats.get('total_drugs', 0)}")
print(f"    - Unique: {stats.get('unique_drugs', 0)}")

print("\n>> Scraping Logs:")
for status, count in stats.get('scraping_logs', {}).items():
    print(f"  {status}: {count}")

# Step 5: Example queries
print("\n" + "="*80)
print("STEP 5: EXAMPLE QUERIES")
print("="*80)

# Search for a drug
print("\n>> Query 1: Search for 'Metformin'")
results = db.search_drugs('Metformin')
if results:
    for drug in results[:3]:
        print(f"  - {drug['drug_name']} in {drug['insurer_name']} {drug['plan_name']}")
        print(f"    Category: {drug['category']}, Tier: {drug.get('tier', '?')}")
else:
    print("  [NOT FOUND] No results")

# Get coverage for a drug
print("\n>> Query 2: Which plans cover 'Adalimumab'?")
coverage = db.get_coverage_for_drug('Adalimumab')
if coverage:
    for plan in coverage:
        limit = plan['annual_limit_inr']
        tier = plan.get('tier', '?')
        pa = 'Yes' if plan['prior_auth'] else 'No'
        print(f"  - {plan['insurer_name']} {plan['plan_name']}")
        print(f"    Coverage: Rs.{limit:,}, Tier: {tier}, PA Required: {pa}")
else:
    print("  [NOT FOUND] No coverage found")

# Get all drugs for a plan
print("\n>> Query 3: All drugs in first plan")
if scraped_plans:
    plan = scraped_plans[0]
    drugs = db.get_formulary_drugs(plan['id'])
    print(f"  Plan: {plan['plan_name']}")
    print(f"  Drugs: {len(drugs)}")
    if drugs:
        print(f"  Sample:")
        for drug in drugs[:5]:
            print(f"    - {drug['drug_name']} ({drug.get('category', 'Unknown')})")

# Final summary
print("\n" + "="*80)
print("PIPELINE EXECUTION SUMMARY")
print("="*80)

print(f"\n>> Results:")
print(f"  Plans scraped: {len(scraped_plans)}")
print(f"  PDFs downloaded: {len(downloaded_pdfs)}")
print(f"  Total drugs in DB: {stats.get('total_drugs', 0)}")
print(f"  Unique drugs: {stats.get('unique_drugs', 0)}")

print(f"\n>> Data Quality:")
scraped_count = stats.get('scraped_plans', 0)
total_count = stats.get('total_plans', 0)
if total_count > 0:
    scraped_pct = (scraped_count / total_count) * 100
    print(f"  Real data: {scraped_pct:.1f}% of plans")

parsed_count = stats.get('pdfs_parsed', 0)
pdf_count = stats.get('total_pdfs', 0)
if pdf_count > 0:
    parsed_pct = (parsed_count / pdf_count) * 100
    print(f"  PDFs parsed: {parsed_pct:.1f}% success rate")

print(f"\n>> Database:")
print(f"  Location: data/insurance_data.db")
print(f"  Tables: 4 (plans, pdfs, drugs, logs)")
print(f"  Status: Operational")

print("\n" + "="*80)
print("PIPELINE STATUS: COMPLETE")
print("="*80)
print("")

db.close()
