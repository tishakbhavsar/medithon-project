"""
ICMR PDF Ingester
=================

PHASE 4b: Download and parse ICMR guideline PDFs.

Workflow:
1. Download ICMR PDF from URL
2. Parse with PDFGuidelineParser
3. Map drug mentions to RxCUIs (using Phase 1 RxNorm client)
4. Create Guideline + GuidelineRecommendation entities
5. Store in graph

Sources:
- ICMR Guidelines: https://main.icmr.nic.in/content/guidelines
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from typing import List, Dict, Optional, Any
import requests
from pathlib import Path
from dataclasses import dataclass

from phase4_clinical_guidelines.parsers.pdf_guideline_parser import PDFGuidelineParser
from ontology.entities import Guideline, GuidelineRecommendation


@dataclass
class ICMRGuidelineSource:
    """ICMR guideline source information."""
    title: str
    year: int
    condition: str
    url: str
    filename: str


class ICMRPDFIngester:
    """
    Ingest ICMR guidelines from PDF documents.
    
    Phase 4b: Parses real ICMR PDFs and creates ontology entities.
    """
    
    def __init__(self, download_dir: str = "./data/icmr_guidelines"):
        """
        Initialize ingester.
        
        Args:
            download_dir: Directory to store downloaded PDFs
        """
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        
        self.parser = PDFGuidelineParser()
        
        # ICMR guideline catalog (to be expanded)
        self.guideline_catalog: List[ICMRGuidelineSource] = [
            # NOTE: These are placeholder URLs
            # In production, scrape actual ICMR website for current links
            ICMRGuidelineSource(
                title="ICMR Guidelines for Management of Hypertension",
                year=2020,
                condition="Hypertension",
                url="https://main.icmr.nic.in/sites/default/files/guidelines/Hypertension.pdf",
                filename="icmr_2020_hypertension.pdf"
            ),
            ICMRGuidelineSource(
                title="ICMR Guidelines for Management of Type 2 Diabetes",
                year=2020,
                condition="Type 2 Diabetes",
                url="https://main.icmr.nic.in/sites/default/files/guidelines/Diabetes.pdf",
                filename="icmr_2020_diabetes.pdf"
            ),
        ]
    
    def download_pdf(self, source: ICMRGuidelineSource, force: bool = False) -> Optional[Path]:
        """
        Download ICMR PDF.
        
        Args:
            source: Guideline source info
            force: Force re-download if file exists
            
        Returns:
            Path to downloaded file, or None if failed
        """
        file_path = self.download_dir / source.filename
        
        # Skip if already downloaded
        if file_path.exists() and not force:
            print(f"✓ Already downloaded: {source.filename}")
            return file_path
        
        try:
            print(f"Downloading: {source.title}...")
            print(f"  URL: {source.url}")
            
            response = requests.get(source.url, timeout=30)
            response.raise_for_status()
            
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            print(f"✓ Downloaded: {file_path}")
            return file_path
        
        except Exception as e:
            print(f"✗ Failed to download {source.filename}: {e}")
            return None
    
    def ingest_guideline(
        self, 
        source: ICMRGuidelineSource,
        drug_rxcui_map: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Ingest a single ICMR guideline.
        
        Args:
            source: Guideline source
            drug_rxcui_map: Mapping of INN to RxCUI (from Phase 1)
            
        Returns:
            Dict with guideline entity and recommendations
        """
        drug_rxcui_map = drug_rxcui_map or {}
        
        # Download PDF
        pdf_path = self.download_pdf(source)
        if not pdf_path or not pdf_path.exists():
            return {
                "success": False,
                "error": "Failed to download PDF",
                "guideline": None,
                "recommendations": []
            }
        
        # Parse PDF
        parse_result = self.parser.parse_pdf(str(pdf_path))
        if not parse_result["success"]:
            return {
                "success": False,
                "error": parse_result.get("error", "Parse failed"),
                "guideline": None,
                "recommendations": []
            }
        
        # Create Guideline entity
        guideline_id = Guideline.generate_id(
            source="ICMR",
            year=source.year,
            topic=source.condition
        )
        
        guideline = Guideline(
            guideline_id=guideline_id,
            title=source.title,
            source="ICMR",
            year=source.year,
            condition=source.condition,
            country="IN",
            url=source.url
        )
        
        # Create GuidelineRecommendation entities
        recommendations = []
        for rec_data in parse_result["recommendations"]:
            # Try to map drug mentions to RxCUIs
            drug_rxcui = None
            if rec_data.drug_mentions:
                # Take first drug mention and try to map
                for drug_name in rec_data.drug_mentions:
                    if drug_name.lower() in drug_rxcui_map:
                        drug_rxcui = drug_rxcui_map[drug_name.lower()]
                        break
            
            recommendation = GuidelineRecommendation(
                recommendation_id=GuidelineRecommendation.generate_id(
                    guideline_id,
                    rec_data.text,
                    drug_rxcui
                ),
                guideline_id=guideline_id,
                recommendation_text=rec_data.text,
                drug_rxcui=drug_rxcui,
                recommendation_class=rec_data.recommendation_class,
                evidence_level=rec_data.evidence_level,
                condition=source.condition,
                metadata={
                    "page_number": rec_data.page_number,
                    "drug_mentions": rec_data.drug_mentions
                }
            )
            recommendations.append(recommendation)
        
        return {
            "success": True,
            "guideline": guideline,
            "recommendations": recommendations,
            "pdf_path": str(pdf_path)
        }
    
    def ingest_all(self, drug_rxcui_map: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Ingest all ICMR guidelines in catalog.
        
        Args:
            drug_rxcui_map: Mapping of INN to RxCUI
            
        Returns:
            Summary of ingestion results
        """
        results = {
            "total": len(self.guideline_catalog),
            "successful": 0,
            "failed": 0,
            "guidelines": [],
            "total_recommendations": 0
        }
        
        for source in self.guideline_catalog:
            print(f"\n{'=' * 80}")
            print(f"Ingesting: {source.title}")
            print('=' * 80)
            
            result = self.ingest_guideline(source, drug_rxcui_map)
            
            if result["success"]:
                results["successful"] += 1
                results["guidelines"].append(result["guideline"])
                results["total_recommendations"] += len(result["recommendations"])
                print(f"✓ Success: {len(result['recommendations'])} recommendations extracted")
            else:
                results["failed"] += 1
                print(f"✗ Failed: {result.get('error', 'Unknown error')}")
        
        return results
    
    def add_guideline_source(self, source: ICMRGuidelineSource):
        """Add a new guideline source to the catalog."""
        self.guideline_catalog.append(source)


# Demo usage
if __name__ == "__main__":
    print("=" * 80)
    print("ICMR PDF Ingester")
    print("=" * 80)
    print("\nThis ingests ICMR clinical guideline PDFs and creates ontology entities.")
    
    ingester = ICMRPDFIngester(download_dir="./data/icmr_guidelines")
    
    print(f"\nGuideline Catalog: {len(ingester.guideline_catalog)} guidelines")
    for source in ingester.guideline_catalog:
        print(f"  • {source.title} ({source.year})")
    
    print("\n" + "=" * 80)
    print("NOTE: PDF URLs are placeholders")
    print("=" * 80)
    print("\nTo use with real ICMR PDFs:")
    print("1. Update guideline_catalog with actual URLs from ICMR website")
    print("2. Or manually download PDFs to ./data/icmr_guidelines/")
    print("3. Run: ingester.ingest_all(drug_rxcui_map)")
    
    print("\n" + "=" * 80)
    print("Example Usage")
    print("=" * 80)
    print("""
# Map drug INN names to RxCUIs (from Phase 1)
drug_map = {
    "metoprolol": "6918",
    "atenolol": "18631",
    "metformin": "6809",
    "enalapril": "3827",
    "lisinopril": "29046",
}

# Ingest all guidelines
results = ingester.ingest_all(drug_map)

print(f"Ingested {results['successful']} guidelines")
print(f"Total recommendations: {results['total_recommendations']}")

for guideline in results['guidelines']:
    print(f"  {guideline.guideline_id}: {guideline.title}")
""")
