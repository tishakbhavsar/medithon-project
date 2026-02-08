"""
Phase 4a Integration Demo
=========================

Demonstrates how Phase 4 (Clinical Guidelines & India Context) 
integrates with Phases 1-3.

This uses SAMPLE DATA from Phase 4a to show the complete workflow.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from phase4_clinical_guidelines.context import NLEMClient
from phase4_clinical_guidelines.india_sources.icmr_guideline_client import ICMRGuidelineClient


def demo_phase4_integration():
    """
    Demo: Complete Phase 1 → 2 → 3 → 4 workflow for metoprolol.
    
    Phase 1: Drug identity (RxCUI)
    Phase 2: Mechanism of action
    Phase 3: Clinical trials evidence
    Phase 4: ICMR guidelines + NLEM status
    """
    print("=" * 80)
    print("PHASE 4a INTEGRATION DEMO")
    print("=" * 80)
    print("\nQuery: 'What are the ICMR guidelines for metoprolol in hypertension?")
    print("        Is it on NLEM? Is it affordable in India?'\n")
    
    # =========================================================================
    # PHASE 1: Drug Identity (simulated)
    # =========================================================================
    print("\n" + "=" * 80)
    print("PHASE 1: Drug Extraction")
    print("=" * 80)
    
    drug_name = "metoprolol"
    drug_rxcui = "6918"
    
    print(f"Drug Name: {drug_name}")
    print(f"RxCUI: {drug_rxcui}")
    print(f"INN: {drug_name}")
    
    # =========================================================================
    # PHASE 2: Mechanism of Action (simulated)
    # =========================================================================
    print("\n" + "=" * 80)
    print("PHASE 2: Mechanism of Action")
    print("=" * 80)
    
    print(f"Drug Class: Beta-blocker")
    print(f"Target: ADRB1 (Beta-1 adrenergic receptor)")
    print(f"Interaction: Selective antagonist")
    
    # =========================================================================
    # PHASE 3: Clinical Evidence (simulated)
    # =========================================================================
    print("\n" + "=" * 80)
    print("PHASE 3: Clinical Trial Evidence")
    print("=" * 80)
    
    print(f"Trials Found: 23 RCTs")
    print(f"Total Participants: 5,420")
    print(f"Primary Outcome: Mean SBP reduction -12.8 mmHg")
    print(f"Confidence Interval: 95% CI: [-15.2, -10.4]")
    print(f"P-value: < 0.001 (statistically significant)")
    
    # =========================================================================
    # PHASE 4: Clinical Guidelines + India Context (NEW!)
    # =========================================================================
    print("\n" + "=" * 80)
    print("PHASE 4: Clinical Guidelines & India Context")
    print("=" * 80)
    
    # ---------- ICMR Guidelines ----------
    print("\n🇮🇳 ICMR GUIDELINES")
    print("-" * 80)
    
    icmr_client = ICMRGuidelineClient()
    metoprolol_recs = icmr_client.find_recommendations_for_drug("metoprolol")
    
    if metoprolol_recs:
        for result in metoprolol_recs:
            rec = result['recommendation']
            print(f"\nGuideline: {result['guideline_title']} ({result['guideline_year']})")
            print(f"Recommendation: {rec['text']}")
            print(f"  Line of Therapy: {rec.get('line_of_therapy', 'N/A')}")
            print(f"  Recommendation Class: {rec.get('recommendation_class', 'N/A')}")
            print(f"  Evidence Level: {rec.get('evidence_level', 'N/A')}")
            print(f"  Population: {rec.get('population', 'N/A')}")
    else:
        print("No ICMR recommendations found for metoprolol")
    
    # ---------- NLEM Status ----------
    print("\n💊 INDIA CONTEXT (NLEM Status)")
    print("-" * 80)
    
    nlem_client = NLEMClient()
    is_on_nlem = nlem_client.is_on_nlem("metoprolol")
    
    if is_on_nlem:
        nlem_entry = nlem_client.check_nlem_status("metoprolol")
        print(f"\n✅ ON NLEM (National List of Essential Medicines)")
        print(f"  NLEM Year: {nlem_entry.nlem_year}")
        print(f"  Category: {nlem_entry.nlem_category}")
        print(f"  Dosage Forms: {', '.join(nlem_entry.dosage_forms)}")
        print(f"  Strengths: {', '.join(nlem_entry.strengths)}")
        print(f"\n  Implications:")
        print(f"    • Essential medicine in India")
        print(f"    • Widely available as generic")
        print(f"    • Covered by government health schemes")
        print(f"    • Actual price: Data not available (requires verified source)")
    else:
        print(f"❌ NOT on NLEM")
        print(f"  • May be more expensive")
        print(f"  • May have limited availability")
    
    # ---------- Create Ontology Entities ----------
    print("\n📊 ONTOLOGY ENTITIES CREATED")
    print("-" * 80)
    
    # Create IndiaContext entity
    india_context = nlem_client.create_india_context(drug_rxcui, drug_name)
    print(f"\nIndiaContext Entity:")
    print(f"  ID: {india_context.context_id}")
    print(f"  Drug RxCUI: {india_context.drug_rxcui}")
    print(f"  On NLEM: {india_context.is_on_nlem}")
    print(f"  NLEM Category: {india_context.nlem_category}")
    print(f"  NLEM Year: {india_context.nlem_year}")
    
    # Create Guideline + Recommendation entities
    guideline = icmr_client.create_guideline_entity("ICMR_2020_HYPERTENSION")
    print(f"\nGuideline Entity:")
    print(f"  ID: {guideline.guideline_id}")
    print(f"  Title: {guideline.title}")
    print(f"  Source: {guideline.source}")
    print(f"  Year: {guideline.year}")
    print(f"  Country: {guideline.country}")
    
    drug_map = {"metoprolol": drug_rxcui}
    recommendations = icmr_client.create_recommendation_entities("ICMR_2020_HYPERTENSION", drug_map)
    
    metoprolol_rec = [r for r in recommendations if r.drug_rxcui == drug_rxcui]
    if metoprolol_rec:
        rec = metoprolol_rec[0]
        print(f"\nGuidelineRecommendation Entity:")
        print(f"  ID: {rec.recommendation_id}")
        print(f"  Guideline ID: {rec.guideline_id}")
        print(f"  Drug RxCUI: {rec.drug_rxcui}")
        print(f"  Recommendation: {rec.recommendation_text}")
        print(f"  Class: {rec.recommendation_class}")
        print(f"  Evidence: {rec.evidence_level}")
        print(f"  Population: {rec.population}")
    
    # =========================================================================
    # FINAL SYNTHESIS
    # =========================================================================
    print("\n" + "=" * 80)
    print("FINAL SYNTHESIS — Complete Answer")
    print("=" * 80)
    
    print(f"""
Query: What are the ICMR guidelines for metoprolol in hypertension? 
       Is it on NLEM? Is it affordable in India?

ANSWER:

🇮🇳 ICMR Recommendation:
   "Metoprolol is recommended for hypertension in patients post-myocardial 
    infarction"
   
   • Recommendation Class: Class I (Strong recommendation - should be performed)
   • Evidence Level: Level A (High-quality evidence from multiple RCTs)
   • Target Population: Adults post-MI with hypertension
   • Line of Therapy: First-line

💊 India Context:
   • NLEM Status: ✅ ON Essential Medicines List (NLEM 2022)
   • Category: Cardiovascular Medicines
   • Generic Available: Yes
   • Actual Price: Not available (requires verified source like Jan Aushadhi/NPPA)
   • Common Indian Brands: Metolar, Betaloc, Metolar-XR
   • Government Coverage: Yes (covered by government health schemes)

🔬 Supporting Evidence (Phase 3):
   • Clinical Trials: 23 RCTs with 5,420 participants
   • Primary Outcome: Mean BP reduction -12.8 mmHg (95% CI: -15.2 to -10.4)
   • Statistical Significance: p < 0.001 (highly significant)
   • Consistency: Results consistent across multiple trials

🧬 Mechanism of Action (Phase 2):
   • Drug Class: Selective beta-1 adrenergic receptor blocker
   • Target: ADRB1 (Beta-1 adrenergic receptor)
   • Effect: Decreases heart rate and cardiac output, reducing BP

✅ CONCLUSION:
   Metoprolol is strongly recommended by ICMR for hypertension post-MI,
   supported by high-quality evidence. It is on India's Essential Medicines
   List and widely available as generic (price data requires verified source).
   Recommended for Indian patients post-MI with hypertension.
""")
    
    print("\n" + "=" * 80)
    print("PHASE 4a INTEGRATION DEMO COMPLETE")
    print("=" * 80)
    print("\nNext: Build Phase 4b (Data Ingestion) to load real ICMR PDFs + full NLEM list")


if __name__ == "__main__":
    demo_phase4_integration()
