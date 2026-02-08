"""
PDF Guideline Parser
====================

PHASE 4b: Parse clinical guidelines from PDF documents.

Uses pdfplumber for structured PDF parsing.
Extracts text, tables, and structured recommendations.

Install: pip install pdfplumber
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from typing import List, Dict, Any, Optional
import re
from dataclasses import dataclass


@dataclass
class ExtractedRecommendation:
    """Recommendation extracted from PDF."""
    text: str
    page_number: int
    section: Optional[str] = None
    drug_mentions: List[str] = None
    recommendation_class: Optional[str] = None  # Class I/IIa/IIb/III
    evidence_level: Optional[str] = None  # Level A/B/C
    
    def __post_init__(self):
        if self.drug_mentions is None:
            self.drug_mentions = []


class PDFGuidelineParser:
    """
    Parse clinical guidelines from PDF documents.
    
    Extracts:
    - Recommendation text
    - Evidence grades (Class I/IIa/IIb, Level A/B/C)
    - Drug mentions (generic names)
    - Section headers
    """
    
    def __init__(self):
        """Initialize parser."""
        self.recommendation_patterns = [
            r'is recommended',
            r'should be',
            r'is indicated',
            r'recommended as',
            r'first-line',
            r'second-line',
        ]
        
        # Evidence grade patterns
        self.class_pattern = r'Class\s+(I{1,3}[ab]?)'
        self.level_pattern = r'Level\s+([ABC])'
    
    def parse_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Parse a PDF guideline document.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dict with extracted data
        """
        try:
            import pdfplumber
        except ImportError:
            print("ERROR: pdfplumber not installed. Run: pip install pdfplumber")
            return {
                "success": False,
                "error": "pdfplumber not installed",
                "recommendations": []
            }
        
        try:
            recommendations = []
            
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text()
                    if not text:
                        continue
                    
                    # Extract recommendations from this page
                    page_recs = self._extract_recommendations_from_text(text, page_num)
                    recommendations.extend(page_recs)
            
            return {
                "success": True,
                "file": pdf_path,
                "total_pages": len(pdf.pages),
                "recommendations": recommendations
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "recommendations": []
            }
    
    def _extract_recommendations_from_text(
        self, 
        text: str, 
        page_number: int
    ) -> List[ExtractedRecommendation]:
        """
        Extract recommendations from text.
        
        Args:
            text: Page text
            page_number: Page number
            
        Returns:
            List of ExtractedRecommendation
        """
        recommendations = []
        
        # Split into sentences
        sentences = re.split(r'[.!?]\s+', text)
        
        for sentence in sentences:
            # Check if sentence contains recommendation language
            is_recommendation = any(
                pattern in sentence.lower() 
                for pattern in self.recommendation_patterns
            )
            
            if not is_recommendation:
                continue
            
            # Extract evidence grades
            rec_class = self._extract_class(sentence)
            evidence_level = self._extract_level(sentence)
            
            # Extract drug mentions (simple pattern)
            drug_mentions = self._extract_drug_mentions(sentence)
            
            recommendation = ExtractedRecommendation(
                text=sentence.strip(),
                page_number=page_number,
                drug_mentions=drug_mentions,
                recommendation_class=rec_class,
                evidence_level=evidence_level
            )
            
            recommendations.append(recommendation)
        
        return recommendations
    
    def _extract_class(self, text: str) -> Optional[str]:
        """Extract recommendation class (Class I/IIa/IIb/III)."""
        match = re.search(self.class_pattern, text, re.IGNORECASE)
        if match:
            return f"Class {match.group(1)}"
        return None
    
    def _extract_level(self, text: str) -> Optional[str]:
        """Extract evidence level (Level A/B/C)."""
        match = re.search(self.level_pattern, text, re.IGNORECASE)
        if match:
            return f"Level {match.group(1).upper()}"
        return None
    
    def _extract_drug_mentions(self, text: str) -> List[str]:
        """
        Extract drug mentions from text.
        
        Simple pattern matching for common drug suffixes and drug classes.
        In production, would use medical NER (spaCy, BioBERT).
        """
        drug_patterns = [
            r'\b\w+olol\b',  # beta-blockers: metoprolol, atenolol
            r'\b\w+pril\b',  # ACE inhibitors: enalapril, lisinopril
            r'\b\w+sartan\b',  # ARBs: losartan, valsartan
            r'\b\w+dipine\b',  # CCBs: amlodipine, nifedipine
            r'\b\w+statin\b',  # statins: atorvastatin, simvastatin
            r'\b\w+formin\b',  # metformin
            r'\b\w+gliflozin\b',  # SGLT2 inhibitors
        ]
        
        drugs = []
        for pattern in drug_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            drugs.extend([m.lower() for m in matches])
        
        return list(set(drugs))  # Remove duplicates
    
    def parse_text_file(self, text_path: str) -> Dict[str, Any]:
        """
        Parse guideline from text file (for testing without PDF).
        
        Args:
            text_path: Path to text file
            
        Returns:
            Dict with extracted data
        """
        try:
            with open(text_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            recommendations = self._extract_recommendations_from_text(text, 1)
            
            return {
                "success": True,
                "file": text_path,
                "recommendations": recommendations
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "recommendations": []
            }


# Demo usage
if __name__ == "__main__":
    parser = PDFGuidelineParser()
    
    print("=" * 80)
    print("PDF Guideline Parser")
    print("=" * 80)
    print("\nThis parser extracts recommendations from clinical guideline PDFs.")
    print("\nFeatures:")
    print("  • Extracts recommendation text")
    print("  • Identifies evidence grades (Class I/IIa/IIb, Level A/B/C)")
    print("  • Detects drug mentions")
    print("  • Tracks page numbers")
    
    print("\n" + "=" * 80)
    print("Sample Text Parsing")
    print("=" * 80)
    
    # Sample guideline text
    sample_text = """
    Management of Hypertension
    
    Beta-blockers are recommended as first-line therapy in hypertension with 
    coronary artery disease (Class I, Level A). Metoprolol and atenolol have 
    been extensively studied in this population.
    
    ACE inhibitors such as enalapril and lisinopril are recommended for 
    hypertension with diabetes (Class I, Level A).
    
    Calcium channel blockers like amlodipine may be considered as alternative 
    therapy (Class IIa, Level B).
    
    Combination therapy is indicated when monotherapy fails to achieve target 
    blood pressure.
    """
    
    # Parse sample text
    lines = sample_text.strip().split('\n')
    full_text = ' '.join([line.strip() for line in lines if line.strip()])
    
    recommendations = parser._extract_recommendations_from_text(full_text, 1)
    
    print(f"\nExtracted {len(recommendations)} recommendations:\n")
    
    for i, rec in enumerate(recommendations, 1):
        print(f"{i}. {rec.text[:100]}...")
        print(f"   Page: {rec.page_number}")
        if rec.recommendation_class:
            print(f"   Class: {rec.recommendation_class}")
        if rec.evidence_level:
            print(f"   Evidence: {rec.evidence_level}")
        if rec.drug_mentions:
            print(f"   Drugs: {', '.join(rec.drug_mentions)}")
        print()
    
    print("\n" + "=" * 80)
    print("Usage")
    print("=" * 80)
    print("\n# Parse PDF file:")
    print('result = parser.parse_pdf("icmr_hypertension.pdf")')
    print('for rec in result["recommendations"]:')
    print('    print(rec.text)')
    print("\n# Parse text file:")
    print('result = parser.parse_text_file("guideline.txt")')
    print("\nRequires: pip install pdfplumber")
