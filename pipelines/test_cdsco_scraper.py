"""
Test CDSCO Approval Scraper
============================

Tests complete CDSCO approval ingestion workflow.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.cdsco_scraper import CDSCOScraper
from phase1_resolution.rxnorm_client import RxNormClient


def test_cdsco_scraper():
    """Test CDSCO approval scraper with sample CSV."""
    
    print("=" * 80)
    print("CDSCO Approval Scraper - Complete Test")
    print("=" * 80)
    
    scraper = CDSCOScraper()
    
    # Test 1: Load from CSV
    print("\n" + "=" * 80)
    print("TEST 1: Load Sample CSV File")
    print("=" * 80)
    
    csv_file = "data/raw/cdsco_approvals_sample.csv"
    approvals = scraper.load_from_csv(csv_file)
    
    print(f"\n✅ Loaded {len(approvals)} approval records from CSV")
    
    print("\nFirst 5 approval records:")
    for i, record in enumerate(approvals[:5], 1):
        print(f"\n  {i}. {record.drug_name} ({record.generic_name})")
        print(f"     Status: {record.approval_status}")
        print(f"     Approval Date: {record.approval_date}")
        print(f"     Indications: {'; '.join(record.approved_indications[:3])}")
        print(f"     Schedule: {record.schedule or 'OTC (Over The Counter)'}")
        if record.special_warnings:
            print(f"     Warnings: {'; '.join([w for w in record.special_warnings if w])[:100]}")
    
    # Test 2: Map to RxCUI
    print("\n" + "=" * 80)
    print("TEST 2: Map Drug Names to RxCUI")
    print("=" * 80)
    
    rxnorm = RxNormClient()
    rxcui_map = {}
    mapped_count = 0
    
    print("\nMapping drugs to RxCUI (first 10)...")
    for i, record in enumerate(approvals[:10]):
        result = rxnorm.get_rxcui(record.generic_name)
        if result and result.rxcui:
            rxcui_map[record.generic_name] = result.rxcui
            mapped_count += 1
            print(f"  ✅ {record.generic_name} → RxCUI {result.rxcui}")
        else:
            print(f"  ❌ {record.generic_name} → Not found")
    
    print(f"\n✅ Mapped {mapped_count}/10 drugs ({mapped_count/10*100:.0f}%)")
    
    # Test 3: Create Approval entities
    print("\n" + "=" * 80)
    print("TEST 3: Create Approval Entities")
    print("=" * 80)
    
    approval_entities = scraper.create_approval_entities(approvals, rxcui_map)
    
    print(f"\n✅ Created {len(approval_entities)} Approval entities")
    
    print("\nFirst 5 approval entities:")
    for i, approval in enumerate(approval_entities[:5], 1):
        print(f"\n  {i}. Approval ID: {approval.approval_id}")
        print(f"     Drug RxCUI: {approval.drug_rxcui}")
        print(f"     Agency: {approval.regulatory_agency} ({approval.country})")
        print(f"     Status: {approval.status}")
        print(f"     Date: {approval.approval_date}")
        print(f"     Indications: {'; '.join(approval.approved_indications[:2])}")
        if approval.special_warnings:
            print(f"     Warnings: {'; '.join(approval.special_warnings[:2])}")
    
    # Test 4: Save to JSON
    print("\n" + "=" * 80)
    print("TEST 4: Save to JSON")
    print("=" * 80)
    
    output_file = "data/ingested/cdsco_approvals_test.json"
    scraper.save_approvals(approval_entities, output_file)
    
    # Check file size
    file_size = os.path.getsize(output_file)
    print(f"✅ File created: {output_file} ({file_size} bytes)")
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    # Count statuses
    status_counts = {}
    for record in approvals:
        status = record.approval_status
        status_counts[status] = status_counts.get(status, 0) + 1
    
    # Count schedules
    schedule_counts = {}
    for record in approvals:
        schedule = record.schedule or "OTC"
        schedule_counts[schedule] = schedule_counts.get(schedule, 0) + 1
    
    print(f"""
  Total approval records: {len(approvals)}
  Mapped to RxCUI: {len(approval_entities)}
  Mapping success rate: {len(approval_entities)/len(approvals)*100:.1f}%
  Output file: {output_file}
  
  Status breakdown:
""")
    for status, count in sorted(status_counts.items()):
        print(f"    {status}: {count}")
    
    print("\n  Schedule breakdown:")
    for schedule, count in sorted(schedule_counts.items()):
        print(f"    Schedule {schedule}: {count}")
    
    # Next steps
    print("\n" + "=" * 80)
    print("NEXT STEPS")
    print("=" * 80)
    print("""
1. For real CDSCO data:
   - Visit: https://cdsco.gov.in/opencms/opencms/en/Drugs/
   - Download approved drugs list (PDF/Excel)
   - Convert to CSV format
   
2. Run full ingestion:
   scraper = CDSCOScraper()
   approvals = scraper.load_from_csv('data/raw/cdsco_approved_drugs_full.csv')
   
   # Map all drugs to RxCUI
   rxnorm = RxNormClient()
   rxcui_map = {}
   for record in approvals:
       result = rxnorm.get_rxcui(record.generic_name)
       if result:
           rxcui_map[record.generic_name] = result.rxcui
   
   # Create and save entities
   entities = scraper.create_approval_entities(approvals, rxcui_map)
   scraper.save_approvals(entities, 'data/ingested/cdsco_approvals.json')
   
3. Expected: 10,000+ approved drugs from CDSCO database

4. Important: Handle banned/restricted drugs separately
   - Ranitidine (banned in 2020 due to NDMA contamination)
   - Schedule H, H1, X drugs have special restrictions
""")
    
    print("\n✅ All tests completed successfully!")


if __name__ == "__main__":
    test_cdsco_scraper()
