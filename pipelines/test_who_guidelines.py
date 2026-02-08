"""
Test WHO Guidelines Downloader
================================

Tests WHO guidelines ingestion with mock data.
Since real WHO PDFs require manual download and parsing,
this test creates sample guideline data to demonstrate the pipeline.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
from phase4_clinical_guidelines.global_sources.who_guidelines_client import (
    Guideline, GuidelineRecommendation
)


def create_sample_who_guidelines():
    """Create sample WHO guidelines with recommendations."""
    
    print("=" * 80)
    print("WHO Guidelines Mock Test")
    print("=" * 80)
    
    # Create sample hypertension guideline
    hypertension_recs = [
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_Hypertension_2021",
                "For adults with hypertension, we recommend first-line treatment with ACE inhibitors or calcium channel blockers"
            ),
            guideline_id="WHO_Hypertension_2021",
            recommendation_text="For adults with hypertension, we recommend first-line treatment with ACE inhibitors (e.g., enalapril, lisinopril) or calcium channel blockers (e.g., amlodipine)",
            drug_class="ACE Inhibitors, Calcium Channel Blockers",
            line_of_therapy="first-line",
            recommendation_class="Class I",
            evidence_level="Level A",
            population="Adults with hypertension",
            condition="Hypertension"
        ),
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_Hypertension_2021",
                "For adults with hypertension and diabetes, we recommend ACE inhibitors or ARBs as first-line therapy"
            ),
            guideline_id="WHO_Hypertension_2021",
            recommendation_text="For adults with hypertension and diabetes, we recommend ACE inhibitors or ARBs as first-line therapy",
            drug_class="ACE Inhibitors, ARBs",
            line_of_therapy="first-line",
            recommendation_class="Class I",
            evidence_level="Level B",
            population="Adults with hypertension and diabetes",
            condition="Hypertension with Diabetes"
        ),
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_Hypertension_2021",
                "Beta-blockers may be considered as alternative therapy"
            ),
            guideline_id="WHO_Hypertension_2021",
            recommendation_text="Beta-blockers (e.g., atenolol, metoprolol) may be considered as alternative or add-on therapy for hypertension",
            drug_class="Beta-Blockers",
            line_of_therapy="alternative",
            recommendation_class="Class IIa",
            evidence_level="Level B",
            population="Adults with hypertension",
            condition="Hypertension"
        )
    ]
    
    hypertension_guideline = Guideline(
        guideline_id="WHO_Hypertension_2021",
        title="WHO Guidelines for Management of Hypertension",
        source="WHO",
        year=2021,
        condition="Hypertension",
        country="GLOBAL",
        url="https://www.who.int/publications/i/item/9789240033986",
        metadata={"guideline_type": "Treatment", "category": "Hypertension", "recommendations": hypertension_recs}
    )
    
    # Create sample diabetes guideline
    diabetes_recs = [
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_Diabetes_2020",
                "For adults with type 2 diabetes, we recommend metformin as first-line therapy"
            ),
            guideline_id="WHO_Diabetes_2020",
            recommendation_text="For adults with type 2 diabetes, we recommend metformin as first-line therapy in addition to lifestyle interventions",
            drug_class="Biguanides",
            line_of_therapy="first-line",
            recommendation_class="Class I",
            evidence_level="Level A",
            population="Adults with type 2 diabetes",
            condition="Type 2 Diabetes"
        ),
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_Diabetes_2020",
                "Consider adding sulfonylureas or DPP-4 inhibitors"
            ),
            guideline_id="WHO_Diabetes_2020",
            recommendation_text="For type 2 diabetes inadequately controlled with metformin, consider adding sulfonylureas (e.g., glimepiride) or DPP-4 inhibitors",
            drug_class="Sulfonylureas, DPP-4 Inhibitors",
            line_of_therapy="second-line",
            recommendation_class="Class IIa",
            evidence_level="Level B",
            population="Adults with type 2 diabetes on metformin",
            condition="Type 2 Diabetes"
        ),
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_Diabetes_2020",
                "For type 1 diabetes, insulin therapy is essential"
            ),
            guideline_id="WHO_Diabetes_2020",
            recommendation_text="For type 1 diabetes, insulin therapy is essential. Consider insulin human or insulin analogs",
            drug_class="Insulin",
            line_of_therapy="first-line",
            recommendation_class="Class I",
            evidence_level="Level A",
            population="Adults with type 1 diabetes",
            condition="Type 1 Diabetes"
        )
    ]
    
    diabetes_guideline = Guideline(
        guideline_id="WHO_Diabetes_2020",
        title="WHO Guidelines for Management of Type 2 Diabetes",
        source="WHO",
        year=2020,
        condition="Diabetes",
        country="GLOBAL",
        url="https://www.who.int/publications/i/item/9789241599979",
        metadata={"guideline_type": "Treatment", "category": "Diabetes", "recommendations": diabetes_recs}
    )
    
    # Create sample cardiovascular guideline
    cvd_recs = [
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_CVD_Prevention_2020",
                "For secondary prevention, we recommend aspirin 75-150mg daily"
            ),
            guideline_id="WHO_CVD_Prevention_2020",
            recommendation_text="For secondary prevention of cardiovascular disease, we recommend aspirin 75-150mg daily",
            drug_class="Antiplatelet Agents",
            line_of_therapy="first-line",
            recommendation_class="Class I",
            evidence_level="Level A",
            population="Adults with established CVD",
            condition="Cardiovascular Disease Prevention"
        ),
        GuidelineRecommendation(
            recommendation_id=GuidelineRecommendation.generate_id(
                "WHO_CVD_Prevention_2020",
                "For high cardiovascular risk, we recommend statin therapy"
            ),
            guideline_id="WHO_CVD_Prevention_2020",
            recommendation_text="For adults with high cardiovascular risk, we recommend statin therapy (e.g., atorvastatin 20mg, simvastatin 40mg)",
            drug_class="Statins",
            line_of_therapy="first-line",
            recommendation_class="Class I",
            evidence_level="Level A",
            population="Adults with high CVD risk",
            condition="Cardiovascular Risk Reduction"
        )
    ]
    
    cvd_guideline = Guideline(
        guideline_id="WHO_CVD_Prevention_2020",
        title="WHO Guidelines for Cardiovascular Disease Prevention",
        source="WHO",
        year=2020,
        condition="Cardiovascular Disease",
        country="GLOBAL",
        url="https://www.who.int/publications/i/item/9789241549714",
        metadata={"guideline_type": "Prevention", "category": "Cardiovascular Disease", "recommendations": cvd_recs}
    )
    
    return [hypertension_guideline, diabetes_guideline, cvd_guideline]


def test_who_guidelines():
    """Test WHO guidelines creation and serialization."""
    
    print("\n" + "=" * 80)
    print("TEST 1: Create Sample Guidelines")
    print("=" * 80)
    
    guidelines = create_sample_who_guidelines()
    
    print(f"\n✅ Created {len(guidelines)} WHO guidelines")
    
    print("\nGuidelines:")
    for guideline in guidelines:
        recs_count = len(guideline.metadata.get("recommendations", []))
        print(f"\n  • {guideline.title}")
        print(f"    Source: {guideline.source}")
        print(f"    Year: {guideline.year}")
        print(f"    Category: {guideline.metadata.get('category', '')}")
        print(f"    Recommendations: {recs_count}")
    
    # Test 2: Display recommendations
    print("\n" + "=" * 80)
    print("TEST 2: Display Recommendations")
    print("=" * 80)
    
    for guideline in guidelines:
        print(f"\n{guideline.title}:")
        recs = guideline.metadata.get("recommendations", [])
        for i, rec in enumerate(recs, 1):
            print(f"\n  {i}. {rec.recommendation_id}")
            print(f"     Text: {rec.recommendation_text[:100]}...")
            print(f"     Drug Class: {rec.drug_class}")
            print(f"     Line of Therapy: {rec.line_of_therapy}")
            print(f"     Recommendation Class: {rec.recommendation_class}")
            print(f"     Evidence Level: {rec.evidence_level}")
    
    # Test 3: Save to JSON
    print("\n" + "=" * 80)
    print("TEST 3: Save to JSON")
    print("=" * 80)
    
    output_file = "data/ingested/who_guidelines_test.json"
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    data = []
    for guideline in guidelines:
        recs = guideline.metadata.get("recommendations", [])
        data.append({
            "guideline_id": guideline.guideline_id,
            "source": guideline.source,
            "title": guideline.title,
            "year": guideline.year,
            "country": guideline.country,
            "condition": guideline.condition,
            "guideline_type": guideline.metadata.get("guideline_type", ""),
            "category": guideline.metadata.get("category", ""),
            "recommendations": [
                {
                    "recommendation_id": rec.recommendation_id,
                    "guideline_id": rec.guideline_id,
                    "recommendation_text": rec.recommendation_text,
                    "drug_class": rec.drug_class,
                    "line_of_therapy": rec.line_of_therapy,
                    "recommendation_class": rec.recommendation_class,
                    "evidence_level": rec.evidence_level,
                    "population": rec.population,
                    "condition": rec.condition
                }
                for rec in recs
            ]
        })
    
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    file_size = os.path.getsize(output_file)
    print(f"✅ Saved {len(data)} guidelines to {output_file} ({file_size} bytes)")
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    total_recs = sum(len(g.metadata.get("recommendations", [])) for g in guidelines)
    
    print(f"""
  Total guidelines: {len(guidelines)}
  Total recommendations: {total_recs}
  Output file: {output_file}
  
  By Category:
    • Hypertension: {len(guidelines[0].metadata.get("recommendations", []))} recommendations
    • Diabetes: {len(guidelines[1].metadata.get("recommendations", []))} recommendations
    • CVD Prevention: {len(guidelines[2].metadata.get("recommendations", []))} recommendations
  
  Recommendation Class:
    • Class I: {sum(1 for g in guidelines for r in g.metadata.get("recommendations", []) if r.recommendation_class == "Class I")}
    • Class IIa: {sum(1 for g in guidelines for r in g.metadata.get("recommendations", []) if r.recommendation_class == "Class IIa")}
  
  Evidence Level:
    • Level A: {sum(1 for g in guidelines for r in g.metadata.get("recommendations", []) if r.evidence_level == "Level A")}
    • Level B: {sum(1 for g in guidelines for r in g.metadata.get("recommendations", []) if r.evidence_level == "Level B")}
""")
    
    # Next steps
    print("=" * 80)
    print("NEXT STEPS")
    print("=" * 80)
    print("""
1. For real WHO PDFs:
   - Manually download from WHO website
   - Place in data/raw/who_guidelines/
   - Use Phase 4b PDF parser to extract text
   - Parse recommendations using NLP
   
2. WHO Guidelines to download:
   • Hypertension: https://www.who.int/publications/i/item/9789240033986
   • Diabetes: https://www.who.int/publications/i/item/9789241599979
   • Essential Medicines: https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.02
   • Tuberculosis: https://www.who.int/publications/i/item/9789240048126
   • Malaria: https://www.who.int/publications/i/item/guidelines-for-malaria
   
3. Advanced parsing:
   - Extract drug names using Medical NER
   - Map drug names to RxCUI
   - Extract dosages and regimens
   - Link recommendations to NLEM drugs
   
4. Integration:
   - Connect WHO recommendations with NLEM data
   - Link to CDSCO approvals
   - Connect to Jan Aushadhi prices
""")
    
    print("\n✅ All tests completed successfully!")


if __name__ == "__main__":
    test_who_guidelines()
