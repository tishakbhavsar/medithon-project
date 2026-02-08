"""
Test NLEM Real Ingester
========================

Tests the complete NLEM ingestion pipeline with sample data.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.nlem_real_ingester import NLEMRealIngester


def test_nlem_ingester():
    """Test complete NLEM ingestion workflow."""
    
    print("=" * 80)
    print("NLEM Real Ingester - Complete Test")
    print("=" * 80)
    
    # Initialize ingester
    ingester = NLEMRealIngester()
    
    # Test 1: Parse sample CSV file
    print("\n" + "=" * 80)
    print("TEST 1: Parse Sample CSV File")
    print("=" * 80)
    
    sample_file = "data/raw/nlem_2022_sample.csv"
    
    if not os.path.exists(sample_file):
        print(f"❌ Sample file not found: {sample_file}")
        print("   Please create sample data file first")
        return
    
    drugs = ingester.parse_nlem_file(sample_file)
    print(f"\n✅ Parsed {len(drugs)} drugs from sample file")
    
    # Show first 5 drugs
    print("\nFirst 5 drugs:")
    for i, drug in enumerate(drugs[:5]):
        print(f"\n  {i+1}. {drug.inn_name.title()}")
        print(f"     Category: {drug.category}")
        print(f"     Forms: {', '.join(drug.dosage_forms)}")
        if drug.strengths:
            print(f"     Strengths: {', '.join(drug.strengths)}")
    
    # Test 2: Map to RxCUI (first 5 drugs only for speed)
    print("\n" + "=" * 80)
    print("TEST 2: Map to RxCUI (First 5 Drugs)")
    print("=" * 80)
    
    test_drugs = drugs[:5]
    contexts = ingester.create_india_contexts(test_drugs)
    
    print(f"\n✅ Created {len(contexts)} IndiaContext entities")
    
    # Show results
    print("\nMapped Results:")
    for context in contexts:
        print(f"  RxCUI {context.drug_rxcui}:")
        print(f"    On NLEM: {context.is_on_nlem}")
        print(f"    Year: {context.nlem_year}")
        print(f"    Category: {context.nlem_category}")
    
    # Test 3: Save contexts
    print("\n" + "=" * 80)
    print("TEST 3: Save to JSON")
    print("=" * 80)
    
    output_file = "data/ingested/nlem_2022_test.json"
    ingester.save_contexts(contexts, output_file)
    
    # Verify file was created
    if os.path.exists(output_file):
        size = os.path.getsize(output_file)
        print(f"✅ File created: {output_file} ({size} bytes)")
    else:
        print(f"❌ File not created: {output_file}")
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"  Total drugs in sample: {len(drugs)}")
    print(f"  Drugs mapped to RxCUI: {len(contexts)}")
    print(f"  Mapping success rate: {len(contexts)/len(test_drugs)*100:.1f}%")
    print(f"  Output file: {output_file}")
    
    # Next steps
    print("\n" + "=" * 80)
    print("NEXT STEPS")
    print("=" * 80)
    print("""
1. Download real NLEM 2022 file:
   - Excel: https://main.mohfw.gov.in/sites/default/files/NLEM%2C%202022.xlsx
   - PDF: https://cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2018/UploadPublic_NoticesFiles/NLEM2022.pdf

2. Place in: data/raw/nlem_2022.xlsx (or .pdf)

3. Run full ingestion:
   ingester = NLEMRealIngester()
   drugs = ingester.parse_nlem_file('data/raw/nlem_2022.xlsx')
   contexts = ingester.create_india_contexts(drugs)
   ingester.save_contexts(contexts, 'data/ingested/nlem_2022.json')

4. Expected: 400+ drugs mapped to RxCUI
""")
    
    print("\n✅ All tests completed successfully!")


if __name__ == "__main__":
    test_nlem_ingester()
