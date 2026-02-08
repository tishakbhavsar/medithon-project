"""
WHO Guidelines PDF Downloader
==============================

Downloads and processes WHO clinical guidelines PDFs.

Expected: 10+ key WHO guidelines (Hypertension, Diabetes, EML, etc.)
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import json
from typing import List, Dict, Optional
from dataclasses import dataclass

# Import Phase 4b PDF parser
from phase4_clinical_guidelines.parsers.pdf_parser import PDFParser

# Import Phase 4c WHO client
from phase4_clinical_guidelines.global_sources.who_guidelines_client import (
    Guideline, GuidelineRecommendation
)


@dataclass
class WHOGuidelinePDF:
    """WHO guideline PDF metadata."""
    title: str
    url: str
    year: int
    category: str  # e.g., "Hypertension", "Diabetes", "Essential Medicines"
    guideline_type: str  # "Treatment", "Diagnosis", "Essential Medicines List"
    local_path: Optional[str] = None


class WHOGuidelinesDownloader:
    """
    Downloads WHO clinical guidelines PDFs and parses recommendations.
    """
    
    # Key WHO guidelines catalog
    WHO_GUIDELINES = [
        WHOGuidelinePDF(
            title="WHO Guidelines for Management of Hypertension",
            url="https://www.who.int/publications/i/item/9789240033986",
            year=2021,
            category="Hypertension",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for Management of Type 2 Diabetes",
            url="https://www.who.int/publications/i/item/9789241599979",
            year=2020,
            category="Diabetes",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Model List of Essential Medicines (EML)",
            url="https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.02",
            year=2023,
            category="Essential Medicines",
            guideline_type="Essential Medicines List"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for Treatment of Drug-Susceptible Tuberculosis",
            url="https://www.who.int/publications/i/item/9789240048126",
            year=2022,
            category="Tuberculosis",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for Malaria Treatment",
            url="https://www.who.int/publications/i/item/guidelines-for-malaria",
            year=2021,
            category="Malaria",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for HIV Treatment",
            url="https://www.who.int/publications/i/item/9789240031593",
            year=2021,
            category="HIV",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for Management of Asthma",
            url="https://www.who.int/publications/i/item/9789241548828",
            year=2020,
            category="Asthma",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for Chronic Obstructive Pulmonary Disease (COPD)",
            url="https://www.who.int/publications/i/item/chronic-obstructive-pulmonary-disease",
            year=2021,
            category="COPD",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for Mental Health",
            url="https://www.who.int/publications/i/item/9789240025554",
            year=2022,
            category="Mental Health",
            guideline_type="Treatment"
        ),
        WHOGuidelinePDF(
            title="WHO Guidelines for Cardiovascular Disease Prevention",
            url="https://www.who.int/publications/i/item/9789241549714",
            year=2020,
            category="Cardiovascular Disease",
            guideline_type="Prevention"
        )
    ]
    
    def __init__(self, download_dir: str = "data/raw/who_guidelines"):
        """
        Initialize downloader.
        
        Args:
            download_dir: Directory to save PDFs
        """
        self.download_dir = download_dir
        os.makedirs(download_dir, exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        self.pdf_parser = PDFParser()
    
    def download_guideline(self, guideline: WHOGuidelinePDF) -> bool:
        """
        Download a WHO guideline PDF.
        
        Args:
            guideline: Guideline metadata
        
        Returns:
            True if download successful
        """
        print(f"Downloading: {guideline.title}")
        print(f"  URL: {guideline.url}")
        
        # Generate local filename
        filename = f"WHO_{guideline.category.replace(' ', '_')}_{guideline.year}.pdf"
        local_path = os.path.join(self.download_dir, filename)
        
        # Check if already downloaded
        if os.path.exists(local_path):
            print(f"  ✅ Already downloaded: {local_path}")
            guideline.local_path = local_path
            return True
        
        try:
            # WHO PDFs are usually linked from publication pages
            # Need to extract actual PDF URL from publication page
            response = self.session.get(guideline.url, timeout=30)
            response.raise_for_status()
            
            # Parse HTML to find PDF download link
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find PDF link (adapt selector based on WHO website structure)
            pdf_link = soup.find('a', href=lambda x: x and x.endswith('.pdf'))
            
            if pdf_link:
                pdf_url = pdf_link['href']
                if not pdf_url.startswith('http'):
                    pdf_url = f"https://www.who.int{pdf_url}"
                
                print(f"  Found PDF: {pdf_url}")
                
                # Download PDF
                pdf_response = self.session.get(pdf_url, timeout=60)
                pdf_response.raise_for_status()
                
                with open(local_path, 'wb') as f:
                    f.write(pdf_response.content)
                
                guideline.local_path = local_path
                print(f"  ✅ Downloaded to: {local_path}")
                return True
            else:
                print(f"  ❌ PDF link not found")
                return False
        
        except Exception as e:
            print(f"  ❌ Download failed: {e}")
            return False
    
    def download_all_guidelines(self) -> List[WHOGuidelinePDF]:
        """
        Download all WHO guidelines.
        
        Returns:
            List of successfully downloaded guidelines
        """
        print("=" * 80)
        print("Downloading WHO Guidelines")
        print("=" * 80)
        
        downloaded = []
        
        for i, guideline in enumerate(self.WHO_GUIDELINES, 1):
            print(f"\n[{i}/{len(self.WHO_GUIDELINES)}]")
            if self.download_guideline(guideline):
                downloaded.append(guideline)
        
        print(f"\n✅ Downloaded {len(downloaded)}/{len(self.WHO_GUIDELINES)} guidelines")
        return downloaded
    
    def parse_guideline(self, guideline: WHOGuidelinePDF) -> Optional[Guideline]:
        """
        Parse WHO guideline PDF into structured data.
        
        Args:
            guideline: Guideline with local_path set
        
        Returns:
            Guideline entity with recommendations
        """
        if not guideline.local_path:
            print(f"❌ No local path for {guideline.title}")
            return None
        
        print(f"Parsing: {guideline.title}")
        
        try:
            # Extract text from PDF using Phase 4b parser
            text_sections = self.pdf_parser.extract_text_sections(guideline.local_path)
            
            # Extract recommendations from text
            recommendations = self._extract_recommendations(text_sections, guideline.category)
            
            # Create Guideline entity
            guideline_entity = Guideline(
                guideline_id=f"WHO_{guideline.category.replace(' ', '_')}_{guideline.year}",
                organization="WHO",
                title=guideline.title,
                year=guideline.year,
                country="Global",
                guideline_type=guideline.guideline_type,
                category=guideline.category,
                recommendations=recommendations
            )
            
            print(f"  ✅ Extracted {len(recommendations)} recommendations")
            return guideline_entity
        
        except Exception as e:
            print(f"  ❌ Parsing failed: {e}")
            return None
    
    def _extract_recommendations(self, text_sections: Dict[str, str], category: str) -> List[GuidelineRecommendation]:
        """
        Extract drug recommendations from PDF text.
        
        Args:
            text_sections: Parsed PDF sections
            category: Disease category
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Look for recommendation sections
        recommendation_keywords = [
            "recommendation", "first-line", "second-line", "treatment",
            "therapy", "regimen", "drug", "medication"
        ]
        
        for section_title, section_text in text_sections.items():
            lower_title = section_title.lower()
            
            # Check if section contains recommendations
            if any(keyword in lower_title for keyword in recommendation_keywords):
                # Split into individual recommendations
                # (Heuristic: numbered lists, bullet points)
                lines = section_text.split('\n')
                
                for line in lines:
                    line = line.strip()
                    
                    # Skip empty lines
                    if not line:
                        continue
                    
                    # Check if line looks like a recommendation
                    if self._is_recommendation_line(line):
                        rec = GuidelineRecommendation(
                            recommendation_id=f"WHO_{category}_{len(recommendations)+1}",
                            recommendation=line,
                            condition=category,
                            drug_classes=[],  # Would need drug name extraction
                            strength_of_recommendation="",  # Would need parsing
                            quality_of_evidence="",
                            source_guideline=f"WHO {category} Guidelines"
                        )
                        recommendations.append(rec)
        
        return recommendations
    
    def _is_recommendation_line(self, line: str) -> bool:
        """Check if line contains a drug recommendation."""
        recommendation_patterns = [
            "recommend", "suggest", "should", "use", "prescribe",
            "first-line", "second-line", "mg", "tablet", "capsule"
        ]
        line_lower = line.lower()
        return any(pattern in line_lower for pattern in recommendation_patterns)
    
    def save_guidelines(self, guidelines: List[Guideline], output_file: str):
        """Save parsed guidelines to JSON."""
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        data = []
        for guideline in guidelines:
            data.append({
                "guideline_id": guideline.guideline_id,
                "organization": guideline.organization,
                "title": guideline.title,
                "year": guideline.year,
                "country": guideline.country,
                "guideline_type": guideline.guideline_type,
                "category": guideline.category,
                "recommendations": [
                    {
                        "recommendation_id": rec.recommendation_id,
                        "recommendation": rec.recommendation,
                        "condition": rec.condition,
                        "drug_classes": rec.drug_classes,
                        "strength_of_recommendation": rec.strength_of_recommendation,
                        "quality_of_evidence": rec.quality_of_evidence,
                        "source_guideline": rec.source_guideline
                    }
                    for rec in guideline.recommendations
                ]
            })
        
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✅ Saved {len(data)} guidelines to {output_file}")


# Demo usage
if __name__ == "__main__":
    downloader = WHOGuidelinesDownloader()
    
    print("=" * 80)
    print("WHO Guidelines PDF Downloader")
    print("=" * 80)
    
    print("\nThis downloader will:")
    print("1. Download WHO clinical guideline PDFs")
    print("2. Parse PDFs using Phase 4b PDF parser")
    print("3. Extract drug recommendations")
    print("4. Create Guideline entities (Phase 4c)")
    print("5. Save to data/ingested/who_guidelines.json")
    
    print("\n" + "=" * 80)
    print("WHO Guidelines Catalog:")
    print("=" * 80)
    for i, guideline in enumerate(downloader.WHO_GUIDELINES, 1):
        print(f"\n{i}. {guideline.title}")
        print(f"   Year: {guideline.year}")
        print(f"   Category: {guideline.category}")
        print(f"   Type: {guideline.guideline_type}")
        print(f"   URL: {guideline.url}")
    
    print("\n" + "=" * 80)
    print("Usage:")
    print("=" * 80)
    print("""
# Download all WHO guidelines
downloader = WHOGuidelinesDownloader()
downloaded = downloader.download_all_guidelines()

# Parse each guideline
guidelines = []
for guideline_pdf in downloaded:
    guideline = downloader.parse_guideline(guideline_pdf)
    if guideline:
        guidelines.append(guideline)

# Save parsed guidelines
downloader.save_guidelines(guidelines, 'data/ingested/who_guidelines.json')
""")
    
    print("\n" + "=" * 80)
    print("Important Notes:")
    print("=" * 80)
    print("""
⚠️  PDF Parsing Challenges:
  1. WHO PDFs have complex layouts (tables, figures)
  2. Recommendations may span multiple pages
  3. Need to extract strength of recommendation (Strong/Conditional)
  4. Need to extract quality of evidence (High/Moderate/Low)
  5. Drug names need to be mapped to RxCUI

📋 Parsing Strategy:
  1. Use pdfplumber for text extraction (Phase 4b parser)
  2. Identify recommendation sections by keywords
  3. Extract numbered/bulleted recommendations
  4. Parse drug names using Medical NER (Phase 4c)
  5. Map drug names to RxCUI using RxNorm API
""")
    
    print("\n" + "=" * 80)
    print("Next Steps:")
    print("=" * 80)
    print("""
1. Run download_all_guidelines() to fetch PDFs
2. Manually review PDFs to understand structure
3. Refine _extract_recommendations() based on PDF format
4. Integrate with Medical NER for drug name extraction
5. Use RxNorm API to map drugs to RxCUI
""")
