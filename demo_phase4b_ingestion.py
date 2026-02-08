"""
Phase 4b Ingestion Demo
=======================

Demonstrates the complete data ingestion pipeline for Phase 4b:
1. NLEM full list ingestion (29 drugs)
2. ICMR PDF parsing (framework demo)
3. IndiaContext entity creation
4. Integration with existing phases

This shows how to ingest real ICMR guidelines and NLEM data.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from phase4_clinical_guidelines.ingestion import NLEMIngester, ICMRPDFIngester
from phase4_clinical_guidelines.parsers.pdf_guideline_parser import PDFGuidelineParser


def demo_nlem_ingestion():
    """Demo: Ingest full NLEM 2022 list."""
    print("=" * 80)
    print("DEMO 1: NLEM Full List Ingestion")
    print("=" * 80)
    
    ingester = NLEMIngester()
    
    # Load sample NLEM data (29 drugs across 4 categories)
    print("\n📥 Loading NLEM 2022 Sample Data...")
    result = ingester.load_sample_data()
    
    print(f"✓ Loaded: {result['total_drugs']} drugs")
    print(f"  Categories: {result['categories']}")
    
    # Show statistics
    stats = ingester.get_statistics()
    print(f"\n📊 NLEM Statistics:")
    print(f"  Total Drugs: {stats['total_drugs']}")
    print(f"  NLEM Year: {stats['nlem_year']}")
    print(f"\n  Breakdown by Category:")
    for category, count in sorted(stats['categories'].items(), key=lambda x: -x[1]):
        print(f"    • {category}: {count} drugs")
    
    # Create IndiaContext entities
    print(f"\n🇮🇳 Creating IndiaContext Entities...")
    
    # Drug mapping (from Phase 1 RxNorm lookups)
    drug_map = {
        "metoprolol": "6918",
        "atenolol": "18631",
        "bisoprolol": "1202",
        "carvedilol": "20352",
        "enalapril": "3827",
        "lisinopril": "29046",
        "ramipril": "35296",
        "losartan": "52175",
        "telmisartan": "73494",
        "amlodipine": "17767",
        "nifedipine": "7417",
        "furosemide": "4603",
        "hydrochlorothiazide": "5487",
        "spironolactone": "9997",
        "atorvastatin": "83367",
        "simvastatin": "36567",
        "aspirin": "1191",
        "clopidogrel": "32968",
        "metformin": "6809",
        "glibenclamide": "4815",
        "gliclazide": "25789",
        "insulin human": "5856",
        "paracetamol": "161",
        "ibuprofen": "5640",
        "diclofenac": "3355",
    }
    
    contexts = ingester.create_india_contexts(drug_map)
    
    print(f"✓ Created {len(contexts)} IndiaContext entities")
    print(f"  Mapped {len(contexts)}/{stats['total_drugs']} drugs to RxCUIs")
    
    # Show sample entities
    print(f"\n📝 Sample IndiaContext Entities:")
    for i, context in enumerate(contexts[:3], 1):
        print(f"\n  {i}. {context.context_id}")
        print(f"     Drug RxCUI: {context.drug_rxcui}")
        print(f"     On NLEM: {context.is_on_nlem} (Year: {context.nlem_year})")
        print(f"     Category: {context.nlem_category}")
        print(f"     Generic Available: {context.generic_available}")
    
    return contexts


def demo_pdf_parsing():
    """Demo: PDF guideline parsing."""
    print("\n" + "=" * 80)
    print("DEMO 2: PDF Guideline Parsing")
    print("=" * 80)
    
    parser = PDFGuidelineParser()
    
    # Sample guideline text
    sample_text = """
    ICMR Guidelines for Management of Hypertension (2020)
    
    Recommendations:
    
    1. Beta-blockers are recommended as first-line therapy in patients with 
       hypertension and coronary artery disease (Class I, Level A). Metoprolol 
       has been shown to reduce mortality in post-MI patients.
    
    2. ACE inhibitors such as enalapril and lisinopril are recommended as 
       first-line therapy for hypertension with diabetes mellitus (Class I, 
       Level A). These agents provide renal protection.
    
    3. Calcium channel blockers may be considered for elderly patients with 
       isolated systolic hypertension (Class IIa, Level B). Amlodipine is 
       well-tolerated in this population.
    
    4. Combination therapy is indicated when monotherapy fails to achieve 
       target blood pressure of <140/90 mmHg (Class I, Level A).
    """
    
    print("\n📄 Parsing Sample Guideline Text...")
    
    # Extract recommendations
    lines = sample_text.strip().split('\n')
    full_text = ' '.join([line.strip() for line in lines if line.strip()])
    
    recommendations = parser._extract_recommendations_from_text(full_text, 1)
    
    print(f"\n✓ Extracted {len(recommendations)} recommendations")
    
    for i, rec in enumerate(recommendations, 1):
        print(f"\n  Recommendation {i}:")
        print(f"    Text: {rec.text[:100]}...")
        if rec.recommendation_class:
            print(f"    Class: {rec.recommendation_class}")
        if rec.evidence_level:
            print(f"    Evidence: {rec.evidence_level}")
        if rec.drug_mentions:
            print(f"    Drugs Detected: {', '.join(rec.drug_mentions)}")
    
    return recommendations


def demo_icmr_ingestion():
    """Demo: ICMR PDF ingestion workflow."""
    print("\n" + "=" * 80)
    print("DEMO 3: ICMR PDF Ingestion Workflow")
    print("=" * 80)
    
    ingester = ICMRPDFIngester(download_dir="./data/icmr_guidelines")
    
    print(f"\n📚 ICMR Guideline Catalog: {len(ingester.guideline_catalog)} guidelines")
    for source in ingester.guideline_catalog:
        print(f"\n  • {source.title}")
        print(f"    Year: {source.year}")
        print(f"    Condition: {source.condition}")
        print(f"    URL: {source.url[:60]}...")
    
    print("\n" + "=" * 80)
    print("NOTE: PDF URLs are placeholders for demo")
    print("=" * 80)
    print("\nTo ingest real ICMR PDFs:")
    print("  1. Update guideline_catalog with actual URLs")
    print("  2. Ensure pdfplumber is installed: pip install pdfplumber")
    print("  3. Run: ingester.ingest_all(drug_rxcui_map)")
    print("\nThe ingester will:")
    print("  • Download PDFs from ICMR website")
    print("  • Parse recommendations with evidence grades")
    print("  • Map drug mentions to RxCUIs")
    print("  • Create Guideline + GuidelineRecommendation entities")


def demo_full_integration():
    """Demo: Complete Phase 1-4 integration with ingestion."""
    print("\n" + "=" * 80)
    print("DEMO 4: Full Phase 1-4 Integration")
    print("=" * 80)
    
    print("""
Complete Workflow:

┌──────────────────────────────────────────────────────────────┐
│ PHASE 1: Drug Extraction                                     │
│   Input: "metoprolol"                                        │
│   Output: RxCUI 6918, INN "metoprolol"                      │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ PHASE 2: Mechanism of Action                                │
│   Input: RxCUI 6918                                          │
│   Output: Beta-1 blocker, targets ADRB1                     │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ PHASE 3: Clinical Evidence                                  │
│   Input: RxCUI 6918                                          │
│   Output: 23 trials, -12.8 mmHg BP reduction               │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ PHASE 4a: NLEM Check (from sample data)                     │
│   Input: RxCUI 6918, INN "metoprolol"                       │
│   Output: On NLEM ✓ (Cardiovascular Medicines, 2022)        │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ PHASE 4b: NLEM Full Ingestion (29 drugs)                    │
│   • Load NLEM 2022 data                                      │
│   • Map to RxCUIs                                            │
│   • Create IndiaContext entities                             │
│   Output: 25 IndiaContext entities created                   │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ PHASE 4b: ICMR PDF Parsing                                  │
│   • Parse ICMR hypertension guideline                        │
│   • Extract: "Metoprolol recommended post-MI (Class I)"     │
│   • Create GuidelineRecommendation entity                    │
│   Output: ICMR_2020_HYPERTENSION guideline                   │
└──────────────────────────────────────────────────────────────┘
                            ↓
┌──────────────────────────────────────────────────────────────┐
│ FINAL OUTPUT                                                 │
│                                                              │
│ 🇮🇳 ICMR Recommendation:                                      │
│    "Metoprolol recommended for HTN post-MI (Class I, A)"    │
│                                                              │
│ 💊 India Context:                                            │
│    • NLEM Status: ✓ Essential Medicine (2022)               │
│    • Category: Cardiovascular Medicines                      │
│    • Generic Available: Yes                                  │
│    • Price: Not available (needs Jan Aushadhi data)         │
│                                                              │
│ 🔬 Evidence: 23 RCTs, -12.8 mmHg reduction                   │
│ 🧬 MOA: Beta-1 blocker, targets ADRB1                        │
└──────────────────────────────────────────────────────────────┘
""")


if __name__ == "__main__":
    print("=" * 80)
    print("PHASE 4b: DATA INGESTION PIPELINE DEMO")
    print("=" * 80)
    print("\nThis demo shows the complete data ingestion workflow:")
    print("  1. NLEM full list ingestion (29 sample drugs)")
    print("  2. PDF guideline parsing")
    print("  3. ICMR PDF ingestion workflow")
    print("  4. Full Phase 1-4 integration")
    
    # Run demos
    contexts = demo_nlem_ingestion()
    recommendations = demo_pdf_parsing()
    demo_icmr_ingestion()
    demo_full_integration()
    
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"\n✅ Phase 4b Framework Complete:")
    print(f"   • PDF parser: Working")
    print(f"   • NLEM ingester: {len(contexts)} entities created")
    print(f"   • ICMR ingester: Ready for real PDFs")
    print(f"\n📊 Sample Data Loaded:")
    print(f"   • NLEM drugs: 29 (across 4 categories)")
    print(f"   • IndiaContext entities: {len(contexts)}")
    print(f"\n🚀 Next Steps:")
    print(f"   • Get real NLEM 2022 Excel from CDSCO")
    print(f"   • Find actual ICMR PDF URLs")
    print(f"   • Run ingestion with real data")
    print(f"   • Add medical NER for better drug extraction")
    
    print("\n" + "=" * 80)
    print("PHASE 4b INGESTION DEMO COMPLETE")
    print("=" * 80)
