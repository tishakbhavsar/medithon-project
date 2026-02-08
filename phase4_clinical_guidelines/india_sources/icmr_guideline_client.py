"""
ICMR Guideline Client — Indian Council of Medical Research
===========================================================

PHASE 4: Extract clinical guidelines from ICMR PDF documents.

Responsibilities:
- Parse ICMR PDF guidelines (hypertension, diabetes, etc.)
- Extract structured recommendations
- Identify drug mentions and recommendation classes
- Link to conditions
- Return FACTUAL data only (NO interpretation)

Data source: ICMR Guidelines
URL: https://main.icmr.nic.in/content/guidelines

DESIGN PRINCIPLE:
This extracts ONLY what the guideline states.
- ✅ "Beta-blockers are recommended as first-line..." → EXTRACT
- ❌ "This means Drug X is best" → FORBIDDEN (interpretation)
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from ontology.entities import Guideline, GuidelineRecommendation
import re


@dataclass
class ICMRGuideline:
    """Raw ICMR guideline data before entity creation."""
    title: str
    year: int
    condition: str
    url: Optional[str] = None
    recommendations: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.recommendations is None:
            self.recommendations = []


class ICMRGuidelineClient:
    """
    Client to extract guidelines from ICMR PDF documents.
    
    PHASE 4a: Framework + sample data
    PHASE 4b: Real PDF parsing with PyPDF2/pdfplumber + ingestion pipeline
    
    This version uses SAMPLE DATA to test the schema and workflow.
    """
    
    def __init__(self):
        """Initialize with sample ICMR guidelines."""
        self.guidelines: Dict[str, ICMRGuideline] = {}
        self._load_sample_guidelines()
    
    def _load_sample_guidelines(self) -> None:
        """
        Load sample ICMR guideline data.
        
        NOTE: This is SAMPLE DATA for testing the framework.
        In Phase 4b (Data Ingestion), we'll parse real ICMR PDFs.
        """
        # Sample: ICMR Hypertension Guidelines
        hypertension_guideline = ICMRGuideline(
            title="ICMR Guidelines for Management of Hypertension",
            year=2020,
            condition="Hypertension",
            url="https://main.icmr.nic.in/content/guidelines (sample)",
            recommendations=[
                {
                    "text": "Beta-blockers are recommended as first-line therapy in hypertension with coronary artery disease",
                    "drug_class": "beta-blockers",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Class I",
                    "evidence_level": "Level A",
                    "population": "adults with hypertension and coronary artery disease",
                    "condition": "Hypertension with CAD"
                },
                {
                    "text": "ACE inhibitors are recommended as first-line therapy for hypertension with diabetes",
                    "drug_class": "ACE inhibitors",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Class I",
                    "evidence_level": "Level A",
                    "population": "adults with hypertension and diabetes",
                    "condition": "Hypertension with diabetes"
                },
                {
                    "text": "Calcium channel blockers are effective as monotherapy for isolated systolic hypertension in elderly",
                    "drug_class": "calcium channel blockers",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Class IIa",
                    "evidence_level": "Level B",
                    "population": "elderly with isolated systolic hypertension",
                    "condition": "Isolated systolic hypertension"
                },
                {
                    "text": "Metoprolol is recommended for hypertension in patients post-myocardial infarction",
                    "drug_inn": "metoprolol",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Class I",
                    "evidence_level": "Level A",
                    "population": "adults post-MI with hypertension",
                    "condition": "Hypertension post-MI"
                }
            ]
        )
        
        # Sample: ICMR Diabetes Guidelines
        diabetes_guideline = ICMRGuideline(
            title="ICMR Guidelines for Management of Type 2 Diabetes",
            year=2020,
            condition="Type 2 Diabetes",
            url="https://main.icmr.nic.in/content/guidelines (sample)",
            recommendations=[
                {
                    "text": "Metformin is recommended as first-line pharmacological therapy for type 2 diabetes",
                    "drug_inn": "metformin",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Class I",
                    "evidence_level": "Level A",
                    "population": "adults with type 2 diabetes",
                    "condition": "Type 2 Diabetes"
                },
                {
                    "text": "Sulfonylureas can be considered as second-line therapy when metformin is contraindicated or not tolerated",
                    "drug_class": "sulfonylureas",
                    "line_of_therapy": "second-line",
                    "recommendation_class": "Class IIa",
                    "evidence_level": "Level B",
                    "population": "adults with type 2 diabetes, metformin intolerant",
                    "condition": "Type 2 Diabetes"
                },
                {
                    "text": "SGLT2 inhibitors are recommended in type 2 diabetes with established cardiovascular disease",
                    "drug_class": "SGLT2 inhibitors",
                    "line_of_therapy": "add-on",
                    "recommendation_class": "Class I",
                    "evidence_level": "Level A",
                    "population": "adults with type 2 diabetes and CVD",
                    "condition": "Type 2 Diabetes with CVD"
                }
            ]
        )
        
        self.guidelines["ICMR_2020_HYPERTENSION"] = hypertension_guideline
        self.guidelines["ICMR_2020_DIABETES"] = diabetes_guideline
    
    def get_guideline(self, guideline_id: str) -> Optional[ICMRGuideline]:
        """Get a specific ICMR guideline by ID."""
        return self.guidelines.get(guideline_id)
    
    def create_guideline_entity(self, guideline_id: str) -> Optional[Guideline]:
        """
        Create a Guideline entity from ICMR data.
        
        Args:
            guideline_id: Guideline ID (e.g., "ICMR_2020_HYPERTENSION")
            
        Returns:
            Guideline entity
        """
        raw_guideline = self.get_guideline(guideline_id)
        if not raw_guideline:
            return None
        
        return Guideline(
            guideline_id=guideline_id,
            title=raw_guideline.title,
            source="ICMR",
            year=raw_guideline.year,
            condition=raw_guideline.condition,
            country="IN",  # India
            url=raw_guideline.url
        )
    
    def create_recommendation_entities(
        self, 
        guideline_id: str,
        drug_rxcui_map: Optional[Dict[str, str]] = None
    ) -> List[GuidelineRecommendation]:
        """
        Create GuidelineRecommendation entities from ICMR guideline.
        
        Args:
            guideline_id: Guideline ID
            drug_rxcui_map: Mapping of INN names to RxCUIs (from Phase 1)
                           e.g., {"metoprolol": "6918", "metformin": "6809"}
            
        Returns:
            List of GuidelineRecommendation entities
        """
        raw_guideline = self.get_guideline(guideline_id)
        if not raw_guideline:
            return []
        
        drug_rxcui_map = drug_rxcui_map or {}
        recommendations = []
        
        for rec_data in raw_guideline.recommendations:
            # Get drug RxCUI if drug-specific recommendation
            drug_rxcui = None
            if "drug_inn" in rec_data:
                drug_rxcui = drug_rxcui_map.get(rec_data["drug_inn"])
            
            recommendation = GuidelineRecommendation(
                recommendation_id=GuidelineRecommendation.generate_id(
                    guideline_id,
                    rec_data["text"],
                    drug_rxcui
                ),
                guideline_id=guideline_id,
                recommendation_text=rec_data["text"],
                drug_rxcui=drug_rxcui,
                drug_class=rec_data.get("drug_class"),
                line_of_therapy=rec_data.get("line_of_therapy"),
                recommendation_class=rec_data.get("recommendation_class"),
                evidence_level=rec_data.get("evidence_level"),
                population=rec_data.get("population"),
                condition=rec_data.get("condition")
            )
            recommendations.append(recommendation)
        
        return recommendations
    
    def find_recommendations_for_drug(
        self, 
        drug_inn: str,
        condition: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find ICMR recommendations mentioning a specific drug.
        
        Args:
            drug_inn: INN name (e.g., "metoprolol")
            condition: Optional condition filter
            
        Returns:
            List of recommendation dicts with guideline info
        """
        results = []
        
        for guideline_id, guideline in self.guidelines.items():
            # Filter by condition if specified
            if condition and guideline.condition.lower() != condition.lower():
                continue
            
            for rec in guideline.recommendations:
                # Check if drug is mentioned (by INN or class)
                rec_text_lower = rec["text"].lower()
                if drug_inn.lower() in rec_text_lower or rec.get("drug_inn", "").lower() == drug_inn.lower():
                    results.append({
                        "guideline_id": guideline_id,
                        "guideline_title": guideline.title,
                        "guideline_year": guideline.year,
                        "recommendation": rec
                    })
        
        return results
    
    def find_recommendations_by_condition(self, condition: str) -> List[Dict[str, Any]]:
        """
        Find all ICMR recommendations for a condition.
        
        Args:
            condition: Condition name (e.g., "Hypertension", "Type 2 Diabetes")
            
        Returns:
            List of guideline recommendations
        """
        results = []
        
        for guideline_id, guideline in self.guidelines.items():
            if condition.lower() in guideline.condition.lower():
                results.append({
                    "guideline_id": guideline_id,
                    "guideline": guideline
                })
        
        return results
    
    def get_all_guidelines(self) -> List[str]:
        """Get list of all loaded guideline IDs."""
        return list(self.guidelines.keys())


# Demo usage
if __name__ == "__main__":
    client = ICMRGuidelineClient()
    
    print("=" * 80)
    print("ICMR Guideline Client — Indian Council of Medical Research")
    print("=" * 80)
    print(f"\nLoaded guidelines: {len(client.guidelines)}")
    
    # List all guidelines
    print("\n" + "=" * 80)
    print("Available Guidelines")
    print("=" * 80)
    for guideline_id in client.get_all_guidelines():
        guideline = client.get_guideline(guideline_id)
        print(f"\n{guideline_id}")
        print(f"  Title: {guideline.title}")
        print(f"  Year: {guideline.year}")
        print(f"  Condition: {guideline.condition}")
        print(f"  Recommendations: {len(guideline.recommendations)}")
    
    # Test: Find recommendations for metoprolol
    print("\n" + "=" * 80)
    print("Recommendations for METOPROLOL")
    print("=" * 80)
    
    metoprolol_recs = client.find_recommendations_for_drug("metoprolol")
    for result in metoprolol_recs:
        print(f"\nGuideline: {result['guideline_title']} ({result['guideline_year']})")
        rec = result['recommendation']
        print(f"Recommendation: {rec['text']}")
        print(f"  Line of therapy: {rec.get('line_of_therapy')}")
        print(f"  Class: {rec.get('recommendation_class')}")
        print(f"  Evidence: {rec.get('evidence_level')}")
        print(f"  Population: {rec.get('population')}")
    
    # Test: Create entities
    print("\n" + "=" * 80)
    print("Creating Ontology Entities")
    print("=" * 80)
    
    # Map of INN to RxCUI (from Phase 1)
    drug_map = {
        "metoprolol": "6918",
        "metformin": "6809"
    }
    
    # Create Guideline entity
    guideline = client.create_guideline_entity("ICMR_2020_HYPERTENSION")
    print(f"\nGuideline Entity:")
    print(f"  ID: {guideline.guideline_id}")
    print(f"  Title: {guideline.title}")
    print(f"  Source: {guideline.source}")
    print(f"  Country: {guideline.country}")
    
    # Create GuidelineRecommendation entities
    recommendations = client.create_recommendation_entities("ICMR_2020_HYPERTENSION", drug_map)
    print(f"\nGuidelineRecommendation Entities: {len(recommendations)}")
    for i, rec in enumerate(recommendations[:2], 1):  # Show first 2
        print(f"\n  Recommendation {i}:")
        print(f"    ID: {rec.recommendation_id}")
        print(f"    Text: {rec.recommendation_text[:80]}...")
        print(f"    Drug RxCUI: {rec.drug_rxcui}")
        print(f"    Drug Class: {rec.drug_class}")
        print(f"    Line: {rec.line_of_therapy}")
        print(f"    Class: {rec.recommendation_class}")
        print(f"    Evidence: {rec.evidence_level}")
