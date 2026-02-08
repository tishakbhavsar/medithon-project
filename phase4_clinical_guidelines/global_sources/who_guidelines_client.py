"""
WHO Guidelines Client
=====================

PHASE 4c: Extract clinical recommendations from WHO guidelines.

World Health Organization (WHO) Essential Medicines List (EML)
and clinical guidelines for global comparison with Indian sources.

Data sources:
- WHO Essential Medicines List: https://www.who.int/medicines/publications/essentialmedicines/en/
- WHO Clinical Guidelines: https://www.who.int/publications/guidelines/en/
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime

# Import ontology entities
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from ontology.entities import Guideline, GuidelineRecommendation


@dataclass
class WHOGuidelineSource:
    """WHO guideline source metadata."""
    guideline_id: str
    title: str
    year: int
    condition: str
    url: str
    region: str = "Global"  # WHO guidelines are global
    language: str = "English"


class WHOGuidelinesClient:
    """
    Extract recommendations from WHO clinical guidelines.
    
    Phase 4c: Global comparison with Indian guidelines.
    
    WHO provides evidence-based guidelines for:
    - Cardiovascular diseases
    - Diabetes
    - Infectious diseases
    - Cancer
    - Mental health
    """
    
    def __init__(self):
        """Initialize with sample WHO guidelines."""
        self.guidelines: Dict[str, Dict[str, Any]] = {}
        self._load_sample_guidelines()
    
    def _load_sample_guidelines(self) -> None:
        """
        Load sample WHO guidelines.
        
        NOTE: These are SAMPLE guidelines for demonstration.
        In production:
        - Scrape WHO website
        - Parse WHO PDF guidelines
        - Use WHO API if available
        """
        
        # WHO Guideline: Cardiovascular Diseases (Hypertension)
        self.guidelines["who_cvd_hypertension_2021"] = {
            "metadata": WHOGuidelineSource(
                guideline_id="who_cvd_hypertension_2021",
                title="WHO Guideline for the pharmacological treatment of hypertension in adults",
                year=2021,
                condition="Hypertension",
                url="https://www.who.int/publications/i/item/9789240033986",
                region="Global"
            ),
            "recommendations": [
                {
                    "text": "For adults with confirmed hypertension, initiate pharmacological treatment at BP ≥140/90 mmHg",
                    "drug_class": "antihypertensive",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Strong",
                    "evidence_level": "High",
                    "population": "Adults with hypertension",
                    "specific_drugs": ["amlodipine", "enalapril", "losartan", "hydrochlorothiazide"]
                },
                {
                    "text": "Thiazide or thiazide-like diuretics, ACE inhibitors, ARBs, or long-acting CCBs are recommended as first-line antihypertensive agents",
                    "drug_class": "thiazide|ace_inhibitor|arb|ccb",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Strong",
                    "evidence_level": "High",
                    "population": "Adults with hypertension",
                    "specific_drugs": ["hydrochlorothiazide", "enalapril", "losartan", "amlodipine"]
                },
                {
                    "text": "Beta-blockers are not recommended as first-line agents for hypertension unless specific indications (e.g., heart failure, post-MI)",
                    "drug_class": "beta_blocker",
                    "line_of_therapy": "second-line",
                    "recommendation_class": "Conditional",
                    "evidence_level": "Moderate",
                    "population": "Adults with hypertension and specific indications",
                    "specific_drugs": ["metoprolol", "atenolol", "bisoprolol"]
                },
            ]
        }
        
        # WHO Guideline: Diabetes
        self.guidelines["who_diabetes_2020"] = {
            "metadata": WHOGuidelineSource(
                guideline_id="who_diabetes_2020",
                title="WHO Guidelines on the pharmacological treatment of type 2 diabetes",
                year=2020,
                condition="Type 2 Diabetes",
                url="https://www.who.int/publications/i/item/9789241550451",
                region="Global"
            ),
            "recommendations": [
                {
                    "text": "Metformin is recommended as first-line pharmacological therapy for type 2 diabetes",
                    "drug_class": "biguanide",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Strong",
                    "evidence_level": "High",
                    "population": "Adults with type 2 diabetes",
                    "specific_drugs": ["metformin"]
                },
                {
                    "text": "If metformin is contraindicated or not tolerated, sulfonylureas are recommended as alternative first-line therapy",
                    "drug_class": "sulfonylurea",
                    "line_of_therapy": "first-line",
                    "recommendation_class": "Strong",
                    "evidence_level": "Moderate",
                    "population": "Adults with type 2 diabetes (metformin intolerant)",
                    "specific_drugs": ["glibenclamide", "gliclazide"]
                },
                {
                    "text": "For patients with established cardiovascular disease, consider SGLT2 inhibitors or GLP-1 agonists",
                    "drug_class": "sglt2_inhibitor|glp1_agonist",
                    "line_of_therapy": "add-on",
                    "recommendation_class": "Conditional",
                    "evidence_level": "Moderate",
                    "population": "Adults with type 2 diabetes and CVD",
                    "specific_drugs": ["empagliflozin", "dapagliflozin"]
                },
            ]
        }
        
        # WHO Essential Medicines List (EML) 2023 - Cardiovascular
        self.guidelines["who_eml_2023_cvd"] = {
            "metadata": WHOGuidelineSource(
                guideline_id="who_eml_2023_cvd",
                title="WHO Model List of Essential Medicines (23rd List) - Cardiovascular",
                year=2023,
                condition="Cardiovascular Diseases",
                url="https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.02",
                region="Global"
            ),
            "recommendations": [
                {
                    "text": "Beta-blockers (atenolol, bisoprolol, metoprolol) are essential for cardiovascular disease management",
                    "drug_class": "beta_blocker",
                    "line_of_therapy": "essential",
                    "recommendation_class": "Essential",
                    "evidence_level": "High",
                    "population": "Global essential medicines",
                    "specific_drugs": ["atenolol", "bisoprolol", "metoprolol"]
                },
                {
                    "text": "ACE inhibitors (enalapril) are essential for hypertension and heart failure",
                    "drug_class": "ace_inhibitor",
                    "line_of_therapy": "essential",
                    "recommendation_class": "Essential",
                    "evidence_level": "High",
                    "population": "Global essential medicines",
                    "specific_drugs": ["enalapril"]
                },
            ]
        }
    
    def get_guideline(self, guideline_id: str) -> Optional[WHOGuidelineSource]:
        """Get guideline metadata."""
        if guideline_id in self.guidelines:
            return self.guidelines[guideline_id]["metadata"]
        return None
    
    def create_guideline_entity(self, guideline_id: str) -> Optional[Guideline]:
        """Create Guideline entity for WHO guideline."""
        if guideline_id not in self.guidelines:
            return None
        
        metadata = self.guidelines[guideline_id]["metadata"]
        
        guideline = Guideline(
            guideline_id=guideline_id,
            title=metadata.title,
            organization="WHO",
            year=metadata.year,
            region=metadata.region,
            url=metadata.url
        )
        
        return guideline
    
    def create_recommendation_entities(
        self, 
        guideline_id: str,
        drug_map: Dict[str, str]
    ) -> List[GuidelineRecommendation]:
        """
        Create GuidelineRecommendation entities from WHO guideline.
        
        Args:
            guideline_id: WHO guideline ID
            drug_map: Dict mapping INN name to RxCUI
            
        Returns:
            List of GuidelineRecommendation entities
        """
        if guideline_id not in self.guidelines:
            return []
        
        guideline_data = self.guidelines[guideline_id]
        recommendations = []
        
        for rec in guideline_data["recommendations"]:
            # Get RxCUIs for specific drugs
            drug_rxcuis = []
            for drug_inn in rec.get("specific_drugs", []):
                if drug_inn in drug_map:
                    drug_rxcuis.append(drug_map[drug_inn])
            
            # If no specific drugs, use first one or None
            primary_rxcui = drug_rxcuis[0] if drug_rxcuis else None
            
            recommendation = GuidelineRecommendation(
                recommendation_id=f"{guideline_id}_rec_{len(recommendations)+1}",
                guideline_id=guideline_id,
                recommendation_text=rec["text"],
                drug_rxcui=primary_rxcui,
                line_of_therapy=rec["line_of_therapy"],
                recommendation_class=rec["recommendation_class"],
                evidence_level=rec["evidence_level"],
                population=rec.get("population", "")
            )
            
            recommendations.append(recommendation)
        
        return recommendations
    
    def find_recommendations_for_drug(
        self, 
        inn_name: str,
        condition: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find WHO recommendations mentioning a drug.
        
        Args:
            inn_name: INN drug name
            condition: Optional condition filter
            
        Returns:
            List of recommendation dicts with metadata
        """
        results = []
        inn_lower = inn_name.lower()
        
        for guideline_id, guideline_data in self.guidelines.items():
            metadata = guideline_data["metadata"]
            
            # Filter by condition if specified
            if condition and condition.lower() not in metadata.condition.lower():
                continue
            
            for rec in guideline_data["recommendations"]:
                # Check if drug is mentioned
                if inn_lower in [d.lower() for d in rec.get("specific_drugs", [])]:
                    results.append({
                        "guideline_id": guideline_id,
                        "guideline_title": metadata.title,
                        "year": metadata.year,
                        "organization": "WHO",
                        "condition": metadata.condition,
                        "recommendation": rec["text"],
                        "line_of_therapy": rec["line_of_therapy"],
                        "recommendation_class": rec["recommendation_class"],
                        "evidence_level": rec["evidence_level"]
                    })
        
        return results
    
    def find_recommendations_by_condition(self, condition: str) -> List[Dict[str, Any]]:
        """Find all WHO recommendations for a condition."""
        results = []
        condition_lower = condition.lower()
        
        for guideline_id, guideline_data in self.guidelines.items():
            metadata = guideline_data["metadata"]
            
            if condition_lower in metadata.condition.lower():
                for rec in guideline_data["recommendations"]:
                    results.append({
                        "guideline_id": guideline_id,
                        "guideline_title": metadata.title,
                        "year": metadata.year,
                        "organization": "WHO",
                        "condition": metadata.condition,
                        "recommendation": rec["text"],
                        "drug_class": rec.get("drug_class", ""),
                        "line_of_therapy": rec["line_of_therapy"],
                        "recommendation_class": rec["recommendation_class"],
                        "evidence_level": rec["evidence_level"]
                    })
        
        return results
    
    def get_all_guidelines(self) -> List[WHOGuidelineSource]:
        """Get all WHO guidelines."""
        return [data["metadata"] for data in self.guidelines.values()]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about WHO guidelines."""
        total_guidelines = len(self.guidelines)
        total_recommendations = sum(
            len(data["recommendations"]) 
            for data in self.guidelines.values()
        )
        
        conditions = set(
            data["metadata"].condition 
            for data in self.guidelines.values()
        )
        
        return {
            "total_guidelines": total_guidelines,
            "total_recommendations": total_recommendations,
            "conditions_covered": list(conditions),
            "organization": "WHO"
        }


# Demo usage
if __name__ == "__main__":
    who_client = WHOGuidelinesClient()
    
    print("=" * 80)
    print("WHO Guidelines Client")
    print("=" * 80)
    print("\nGlobal clinical guidelines from World Health Organization")
    print("For comparison with India-specific guidelines (ICMR, NLEM)")
    
    stats = who_client.get_statistics()
    print(f"\n📊 Statistics:")
    print(f"  Guidelines: {stats['total_guidelines']}")
    print(f"  Recommendations: {stats['total_recommendations']}")
    print(f"  Conditions: {', '.join(stats['conditions_covered'])}")
    
    print("\n" + "=" * 80)
    print("Available WHO Guidelines")
    print("=" * 80)
    
    for guideline in who_client.get_all_guidelines():
        print(f"\n  {guideline.title}")
        print(f"    Year: {guideline.year}")
        print(f"    Condition: {guideline.condition}")
        print(f"    Region: {guideline.region}")
    
    print("\n" + "=" * 80)
    print("Example: Metoprolol in WHO Guidelines")
    print("=" * 80)
    
    metoprolol_recs = who_client.find_recommendations_for_drug("metoprolol")
    if metoprolol_recs:
        for rec in metoprolol_recs:
            print(f"\n  {rec['guideline_title']} ({rec['year']})")
            print(f"    {rec['recommendation']}")
            print(f"    Class: {rec['recommendation_class']}, Evidence: {rec['evidence_level']}")
            print(f"    Line: {rec['line_of_therapy']}")
    else:
        print("\n  No recommendations found")
    
    print("\n" + "=" * 80)
    print("Example: Hypertension Guidelines")
    print("=" * 80)
    
    htn_recs = who_client.find_recommendations_by_condition("Hypertension")
    print(f"\n  Found {len(htn_recs)} recommendations for Hypertension")
    
    for i, rec in enumerate(htn_recs[:3], 1):  # Show first 3
        print(f"\n  {i}. {rec['recommendation']}")
        print(f"     Class: {rec['recommendation_class']}, Evidence: {rec['evidence_level']}")
        print(f"     Drug class: {rec['drug_class']}")
    
    print("\n" + "=" * 80)
    print("WHO vs ICMR Comparison")
    print("=" * 80)
    print("""
Compare WHO global guidelines with ICMR India-specific guidelines:

1. First-line agents:
   WHO: Thiazides, ACE-I, ARBs, CCBs (NOT beta-blockers)
   ICMR: Beta-blockers included in first-line

2. Beta-blocker positioning:
   WHO: Second-line unless specific indication (post-MI, HF)
   ICMR: First-line for hypertension management

3. Context differences:
   - Cost: Beta-blockers cheaper in India (Jan Aushadhi)
   - Availability: More widely available in India
   - Population: Younger hypertensive population in India
   - Comorbidities: Higher diabetes prevalence

4. Evidence alignment:
   - Both cite Class I, Level A evidence
   - Differences in interpretation for local context
""")
    
    print("\n" + "=" * 80)
    print("Usage")
    print("=" * 80)
    print("""
# Initialize client
who_client = WHOGuidelinesClient()

# Find recommendations for a drug
recommendations = who_client.find_recommendations_for_drug("metoprolol", condition="Hypertension")

# Find all recommendations for a condition
htn_recs = who_client.find_recommendations_by_condition("Hypertension")

# Create ontology entities
guideline_entity = who_client.create_guideline_entity("who_cvd_hypertension_2021")
recommendation_entities = who_client.create_recommendation_entities("who_cvd_hypertension_2021", drug_map)

# Compare with ICMR
who_recs = who_client.find_recommendations_for_drug("metoprolol")
icmr_recs = icmr_client.find_recommendations_for_drug("metoprolol")
# Analyze differences...
""")
    
    print("\n" + "=" * 80)
    print("Data Sources for Production")
    print("=" * 80)
    print("""
To use real WHO guidelines:
1. WHO Guidelines Portal: https://www.who.int/publications/guidelines/en/
   - PDF guidelines for all conditions
   - Downloadable systematically

2. WHO Essential Medicines List: https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.02
   - Updated biennially
   - Excel format available

3. WHO APIs: Check for structured data access
   - May require registration

NOTE: Respect WHO copyright and terms of use.
""")
