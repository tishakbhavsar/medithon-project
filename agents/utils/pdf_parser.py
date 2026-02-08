"""
PDF Parsing Utilities
Extract text and tables from PDFs
"""

import pdfplumber
from typing import Dict, List, Optional
import re
import os


class PDFParser:
    """
    Parse PDFs and extract structured content
    """
    
    def __init__(self, pdf_path: str):
        """
        Initialize parser
        
        Args:
            pdf_path: Path to PDF file
        """
        self.pdf_path = pdf_path
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
    
    def extract_text(self, page_numbers: Optional[List[int]] = None) -> str:
        """
        Extract all text from PDF
        
        Args:
            page_numbers: Specific pages to extract (None = all pages)
            
        Returns:
            Extracted text
        """
        text_parts = []
        
        with pdfplumber.open(self.pdf_path) as pdf:
            pages = pdf.pages if page_numbers is None else [pdf.pages[i] for i in page_numbers]
            
            for page in pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
        
        return '\n\n'.join(text_parts)
    
    def extract_by_sections(self, section_pattern: str = r'^[A-Z][A-Za-z\s]+:') -> List[Dict]:
        """
        Extract text organized by sections
        
        Args:
            section_pattern: Regex pattern to identify section headers
            
        Returns:
            List of dicts with 'title', 'content', 'page'
        """
        sections = []
        current_section = None
        current_content = []
        
        with pdfplumber.open(self.pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if not text:
                    continue
                
                lines = text.split('\n')
                
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                    
                    # Check if this line is a section header
                    if re.match(section_pattern, line):
                        # Save previous section
                        if current_section:
                            sections.append({
                                'title': current_section,
                                'content': '\n'.join(current_content).strip(),
                                'page': page_num
                            })
                        
                        # Start new section
                        current_section = line
                        current_content = []
                    else:
                        current_content.append(line)
        
        # Add final section
        if current_section:
            sections.append({
                'title': current_section,
                'content': '\n'.join(current_content).strip(),
                'page': page_num
            })
        
        return sections
    
    def extract_tables(self, page_numbers: Optional[List[int]] = None) -> List[Dict]:
        """
        Extract tables from PDF
        
        Args:
            page_numbers: Specific pages to extract (None = all pages)
            
        Returns:
            List of dicts with 'page', 'table_data', 'headers'
        """
        tables = []
        
        with pdfplumber.open(self.pdf_path) as pdf:
            pages = pdf.pages if page_numbers is None else [pdf.pages[i] for i in page_numbers]
            
            for page_num, page in enumerate(pages, 1):
                page_tables = page.extract_tables()
                
                for table_idx, table in enumerate(page_tables):
                    if table and len(table) > 0:
                        # First row is often headers
                        headers = table[0] if table else []
                        data = table[1:] if len(table) > 1 else []
                        
                        tables.append({
                            'page': page_num,
                            'table_index': table_idx,
                            'headers': headers,
                            'data': data
                        })
        
        return tables
    
    def extract_metadata(self) -> Dict:
        """
        Extract PDF metadata
        
        Returns:
            Dict with title, author, subject, etc.
        """
        with pdfplumber.open(self.pdf_path) as pdf:
            metadata = pdf.metadata or {}
            
            return {
                'title': metadata.get('Title', ''),
                'author': metadata.get('Author', ''),
                'subject': metadata.get('Subject', ''),
                'creator': metadata.get('Creator', ''),
                'producer': metadata.get('Producer', ''),
                'creation_date': metadata.get('CreationDate', ''),
                'num_pages': len(pdf.pages)
            }
    
    def extract_structured(self) -> Dict:
        """
        Extract everything in structured format
        
        Returns:
            Dict with full_text, sections, tables, metadata
        """
        return {
            'metadata': self.extract_metadata(),
            'full_text': self.extract_text(),
            'sections': self.extract_by_sections(),
            'tables': self.extract_tables()
        }
    
    def search_text(self, pattern: str, case_sensitive: bool = False) -> List[Dict]:
        """
        Search for pattern in PDF
        
        Args:
            pattern: Regex pattern to search
            case_sensitive: Whether search is case-sensitive
            
        Returns:
            List of matches with page, line, text
        """
        flags = 0 if case_sensitive else re.IGNORECASE
        matches = []
        
        with pdfplumber.open(self.pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if not text:
                    continue
                
                lines = text.split('\n')
                for line_num, line in enumerate(lines, 1):
                    if re.search(pattern, line, flags):
                        matches.append({
                            'page': page_num,
                            'line': line_num,
                            'text': line.strip()
                        })
        
        return matches


class ClinicalGuidelinePDFParser(PDFParser):
    """
    Specialized parser for clinical guideline PDFs
    """
    
    def extract_recommendations(self) -> List[Dict]:
        """
        Extract recommendation sections from guidelines
        
        Returns:
            List of recommendations with strength, evidence level
        """
        recommendations = []
        
        # Common patterns for recommendations
        patterns = [
            r'(Recommendation|Grade|Level)\s*[:\-]\s*(.+)',
            r'(Strong|Weak|Conditional)\s+(recommendation|evidence)',
            r'Evidence\s+Level\s*[:\-]\s*([A-D])',
        ]
        
        sections = self.extract_by_sections()
        
        for section in sections:
            if any(keyword in section['title'].lower() for keyword in ['recommendation', 'treatment', 'management']):
                # Look for structured recommendations
                lines = section['content'].split('\n')
                
                current_rec = {}
                for line in lines:
                    for pattern in patterns:
                        match = re.search(pattern, line, re.IGNORECASE)
                        if match:
                            current_rec['text'] = line.strip()
                            current_rec['section'] = section['title']
                            current_rec['page'] = section['page']
                            
                            if current_rec and current_rec not in recommendations:
                                recommendations.append(current_rec.copy())
        
        return recommendations
    
    def extract_drug_mentions(self) -> List[Dict]:
        """
        Extract drug names mentioned in guidelines
        
        Returns:
            List of drug mentions with context
        """
        # Common drug name patterns (this is simplified)
        drug_patterns = [
            r'\b(metformin|glimepiride|insulin|sitagliptin)\b',
            r'\b(amlodipine|atenolol|lisinopril|losartan)\b',
            r'\b(atorvastatin|simvastatin|rosuvastatin)\b',
        ]
        
        mentions = []
        full_text = self.extract_text()
        
        for pattern in drug_patterns:
            matches = re.finditer(pattern, full_text, re.IGNORECASE)
            for match in matches:
                # Get surrounding context (50 chars before and after)
                start = max(0, match.start() - 50)
                end = min(len(full_text), match.end() + 50)
                context = full_text[start:end]
                
                mentions.append({
                    'drug': match.group(1),
                    'context': context.strip()
                })
        
        return mentions


if __name__ == "__main__":
    # Test PDF parser
    import sys
    
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
    else:
        # Try to find a sample PDF
        test_pdfs = [
            "data/icmr_guidelines/diabetes.pdf",
            "data/icmr_guidelines/hypertension.pdf",
        ]
        pdf_path = None
        for test_pdf in test_pdfs:
            if os.path.exists(test_pdf):
                pdf_path = test_pdf
                break
        
        if not pdf_path:
            print("No test PDF found. Usage: python pdf_parser.py <path_to_pdf>")
            sys.exit(1)
    
    print(f"=== Testing PDF Parser ===")
    print(f"PDF: {pdf_path}\n")
    
    parser = PDFParser(pdf_path)
    
    # Test metadata extraction
    print("Metadata:")
    metadata = parser.extract_metadata()
    for key, value in metadata.items():
        print(f"  {key}: {value}")
    
    # Test text extraction
    print("\nFirst 500 characters of text:")
    text = parser.extract_text()
    print(text[:500])
    
    # Test section extraction
    print(f"\nSections found: {len(parser.extract_by_sections())}")
    sections = parser.extract_by_sections()
    for i, section in enumerate(sections[:3], 1):  # Show first 3
        print(f"\n  Section {i}: {section['title']}")
        print(f"    Page: {section['page']}")
        print(f"    Content length: {len(section['content'])} chars")
    
    # Test table extraction
    print(f"\nTables found: {len(parser.extract_tables())}")
