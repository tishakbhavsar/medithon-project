"""
PDF Formulary Parser for Insurance Policy Documents

Extracts drug formulary lists from insurance company policy PDFs including:
- Drug names
- Coverage status
- Prior authorization requirements
- Therapeutic categories
- Sub-limits and restrictions

Supports both text-based and image-based (OCR) PDFs.
"""

import re
import io
import requests
from typing import List, Dict, Optional, Tuple, Set
from pathlib import Path
import logging

# Try importing PDF libraries
try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    logging.warning("pdfplumber not available - install with: pip install pdfplumber")

try:
    from PyPDF2 import PdfReader
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False
    logging.warning("PyPDF2 not available - install with: pip install PyPDF2")

try:
    import pytesseract
    from PIL import Image
    import pdf2image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logging.warning("OCR not available - install with: pip install pytesseract pillow pdf2image")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFFormularyParser:
    """Parser for extracting drug formulary from insurance policy PDFs"""
    
    def __init__(self):
        self.drug_patterns = self._build_drug_patterns()
        self.category_patterns = self._build_category_patterns()
    
    def _build_drug_patterns(self) -> List[re.Pattern]:
        """Build regex patterns for drug name detection"""
        return [
            # Common drug name patterns
            re.compile(r'\b([A-Z][a-z]+(?:ol|il|in|ide|one|ate|azole|mycin|cillin))\b'),  # Drug suffixes
            re.compile(r'\b(Insulin|Metformin|Aspirin|Paracetamol|Ibuprofen)\b', re.IGNORECASE),
            # Brand names (typically capitalized)
            re.compile(r'\b([A-Z][a-z]+[A-Z][a-z]+)\b'),  # Mixed case (e.g., AcipHex)
        ]
    
    def _build_category_patterns(self) -> Dict[str, List[str]]:
        """Build category keywords for classification"""
        return {
            'Diabetes': ['diabetes', 'insulin', 'hypoglycemic', 'antidiabetic'],
            'Cardiovascular': ['cardiac', 'cardiovascular', 'antihypertensive', 'statin', 'anticoagulant'],
            'Antibiotics': ['antibiotic', 'antibacterial', 'antimicrobial'],
            'Oncology': ['cancer', 'oncology', 'chemotherapy', 'antineoplastic'],
            'Immunology': ['immunosuppressant', 'immunology', 'autoimmune'],
            'Respiratory': ['respiratory', 'asthma', 'bronchodilator'],
            'Gastric': ['gastric', 'antacid', 'proton pump', 'h2 blocker'],
            'Analgesics': ['pain', 'analgesic', 'nsaid', 'anti-inflammatory'],
        }
    
    def download_pdf(self, url: str, output_path: Optional[str] = None) -> Optional[str]:
        """Download PDF from URL"""
        try:
            logger.info(f"Downloading PDF from {url}")
            response = requests.get(url, timeout=30, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            response.raise_for_status()
            
            if not output_path:
                output_path = f"data/pdfs/{Path(url).name}"
            
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"Downloaded PDF to {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Error downloading PDF: {e}")
            return None
    
    def extract_text_with_pdfplumber(self, pdf_path: str) -> str:
        """Extract text using pdfplumber (best for structured PDFs)"""
        if not PDFPLUMBER_AVAILABLE:
            logger.warning("pdfplumber not available")
            return ""
        
        try:
            text = ""
            with pdfplumber.open(pdf_path) as pdf:
                logger.info(f"Extracting text from {len(pdf.pages)} pages with pdfplumber")
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Page {page_num} ---\n{page_text}"
            return text
        except Exception as e:
            logger.error(f"Error with pdfplumber: {e}")
            return ""
    
    def extract_text_with_pypdf2(self, pdf_path: str) -> str:
        """Extract text using PyPDF2 (fallback method)"""
        if not PYPDF2_AVAILABLE:
            logger.warning("PyPDF2 not available")
            return ""
        
        try:
            text = ""
            with open(pdf_path, 'rb') as f:
                pdf = PdfReader(f)
                logger.info(f"Extracting text from {len(pdf.pages)} pages with PyPDF2")
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Page {page_num} ---\n{page_text}"
            return text
        except Exception as e:
            logger.error(f"Error with PyPDF2: {e}")
            return ""
    
    def extract_text_with_ocr(self, pdf_path: str) -> str:
        """Extract text using OCR (for image-based PDFs)"""
        if not OCR_AVAILABLE:
            logger.warning("OCR libraries not available")
            return ""
        
        try:
            logger.info("Converting PDF to images for OCR...")
            images = pdf2image.convert_from_path(pdf_path)
            
            text = ""
            for page_num, image in enumerate(images, 1):
                logger.info(f"Running OCR on page {page_num}/{len(images)}")
                page_text = pytesseract.image_to_string(image)
                text += f"\n--- Page {page_num} (OCR) ---\n{page_text}"
            
            return text
        except Exception as e:
            logger.error(f"Error with OCR: {e}")
            return ""
    
    def extract_text(self, pdf_path: str, use_ocr: bool = False) -> str:
        """Extract text from PDF using available methods"""
        logger.info(f"Extracting text from PDF: {pdf_path}")
        
        # Try pdfplumber first (best for tables)
        text = self.extract_text_with_pdfplumber(pdf_path)
        
        # Fallback to PyPDF2
        if not text:
            text = self.extract_text_with_pypdf2(pdf_path)
        
        # Use OCR if enabled and text extraction failed
        if not text and use_ocr:
            logger.info("Text extraction failed, trying OCR...")
            text = self.extract_text_with_ocr(pdf_path)
        
        if not text:
            logger.warning("Could not extract any text from PDF")
        else:
            logger.info(f"Extracted {len(text)} characters from PDF")
        
        return text
    
    def extract_tables_with_pdfplumber(self, pdf_path: str) -> List[List[List[str]]]:
        """Extract tables from PDF using pdfplumber"""
        if not PDFPLUMBER_AVAILABLE:
            return []
        
        try:
            all_tables = []
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    tables = page.extract_tables()
                    if tables:
                        logger.info(f"Found {len(tables)} table(s) on page {page_num}")
                        all_tables.extend(tables)
            return all_tables
        except Exception as e:
            logger.error(f"Error extracting tables: {e}")
            return []
    
    def parse_drug_from_table_row(self, row: List[str]) -> Optional[Dict]:
        """Parse drug information from a table row"""
        if not row or len(row) < 2:
            return None
        
        # Typical formulary table structure:
        # [Drug Name, Category, Generic Available, Prior Auth Required, Tier, Notes]
        
        drug_name = row[0].strip() if row[0] else None
        if not drug_name or len(drug_name) < 3:
            return None
        
        # Skip header rows
        if any(keyword in drug_name.lower() for keyword in ['drug name', 'medication', 'generic name', 'brand name']):
            return None
        
        drug_info = {
            'drug_name': drug_name,
            'covered': True,  # Assume covered if in formulary
        }
        
        # Try to extract category (usually 2nd column)
        if len(row) > 1 and row[1]:
            drug_info['category'] = row[1].strip()
        
        # Look for prior authorization indicators
        row_text = ' '.join(row).lower()
        if any(keyword in row_text for keyword in ['prior auth', 'pa required', 'pre-auth', 'authorization required']):
            drug_info['prior_auth'] = True
        else:
            drug_info['prior_auth'] = False
        
        # Look for generic availability
        if any(keyword in row_text for keyword in ['generic available', 'generic only', 'generic']):
            drug_info['generic_covered'] = True
        
        # Look for tier information
        tier_match = re.search(r'tier\s*(\d+)', row_text, re.IGNORECASE)
        if tier_match:
            drug_info['tier'] = int(tier_match.group(1))
        
        # Look for restrictions
        if any(keyword in row_text for keyword in ['quantity limit', 'ql', 'step therapy', 'st']):
            drug_info['restrictions'] = True
        
        return drug_info
    
    def parse_formulary_from_tables(self, tables: List[List[List[str]]]) -> List[Dict]:
        """Parse drug formulary from extracted tables"""
        formulary = []
        
        for table_idx, table in enumerate(tables):
            logger.info(f"Parsing table {table_idx + 1}/{len(tables)} with {len(table)} rows")
            
            for row_idx, row in enumerate(table):
                drug_info = self.parse_drug_from_table_row(row)
                if drug_info:
                    formulary.append(drug_info)
        
        logger.info(f"Parsed {len(formulary)} drugs from tables")
        return formulary
    
    def parse_drugs_from_text(self, text: str) -> List[Dict]:
        """Parse drug names from plain text (when tables aren't available)"""
        drugs = []
        seen_drugs = set()
        
        # Split into lines
        lines = text.split('\n')
        
        for line in lines:
            # Skip short lines
            if len(line.strip()) < 3:
                continue
            
            # Look for drug names using patterns
            for pattern in self.drug_patterns:
                matches = pattern.findall(line)
                for drug_name in matches:
                    if drug_name and drug_name not in seen_drugs and len(drug_name) > 2:
                        # Basic validation: should look like a drug name
                        if self._looks_like_drug_name(drug_name):
                            seen_drugs.add(drug_name)
                            
                            drug_info = {
                                'drug_name': drug_name,
                                'covered': True,
                                'category': self._infer_category(line),
                            }
                            drugs.append(drug_info)
        
        logger.info(f"Parsed {len(drugs)} drugs from text")
        return drugs
    
    def _looks_like_drug_name(self, name: str) -> bool:
        """Check if string looks like a drug name"""
        # Must be 3+ characters
        if len(name) < 3:
            return False
        
        # Should start with uppercase
        if not name[0].isupper():
            return False
        
        # Common drug suffixes
        drug_suffixes = ['ol', 'il', 'in', 'ide', 'one', 'ate', 'azole', 'mycin', 'cillin', 'pril', 'tan', 'pine']
        if any(name.lower().endswith(suffix) for suffix in drug_suffixes):
            return True
        
        # Known drug names
        known_drugs = [
            'Metformin', 'Aspirin', 'Insulin', 'Paracetamol', 'Ibuprofen', 'Amoxicillin',
            'Atorvastatin', 'Amlodipine', 'Omeprazole', 'Simvastatin', 'Lisinopril'
        ]
        if name in known_drugs:
            return True
        
        return False
    
    def _infer_category(self, context: str) -> str:
        """Infer drug category from context text"""
        context_lower = context.lower()
        
        for category, keywords in self.category_patterns.items():
            if any(keyword in context_lower for keyword in keywords):
                return category
        
        return 'Other'
    
    def parse_formulary_from_pdf(self, pdf_path: str, use_ocr: bool = False) -> List[Dict]:
        """
        Main method: Parse formulary from PDF file
        
        Args:
            pdf_path: Path to PDF file
            use_ocr: Whether to use OCR for image-based PDFs
        
        Returns:
            List of drug dictionaries with coverage information
        """
        logger.info(f"Parsing formulary from PDF: {pdf_path}")
        
        formulary = []
        
        # Try table extraction first (most accurate for formularies)
        tables = self.extract_tables_with_pdfplumber(pdf_path)
        if tables:
            formulary = self.parse_formulary_from_tables(tables)
        
        # Fallback: Parse from plain text
        if not formulary:
            logger.info("No tables found, trying text parsing...")
            text = self.extract_text(pdf_path, use_ocr=use_ocr)
            if text:
                formulary = self.parse_drugs_from_text(text)
        
        # Deduplicate by drug name
        unique_formulary = []
        seen_names = set()
        for drug in formulary:
            drug_name = drug['drug_name']
            if drug_name not in seen_names:
                seen_names.add(drug_name)
                unique_formulary.append(drug)
        
        logger.info(f"Final formulary: {len(unique_formulary)} unique drugs")
        return unique_formulary
    
    def parse_formulary_from_url(self, pdf_url: str, use_ocr: bool = False) -> List[Dict]:
        """Download and parse formulary from PDF URL"""
        pdf_path = self.download_pdf(pdf_url)
        if not pdf_path:
            return []
        
        return self.parse_formulary_from_pdf(pdf_path, use_ocr=use_ocr)


def demo_pdf_parser():
    """Demo: Parse insurance formulary from PDF"""
    print("\n" + "="*70)
    print("PDF FORMULARY PARSER DEMO")
    print("="*70)
    
    parser = PDFFormularyParser()
    
    # Check available libraries
    print("\n>> Available Libraries:")
    print(f"  - pdfplumber: {'[Available]' if PDFPLUMBER_AVAILABLE else '[Not installed]'}")
    print(f"  - PyPDF2: {'[Available]' if PYPDF2_AVAILABLE else '[Not installed]'}")
    print(f"  - OCR (pytesseract): {'[Available]' if OCR_AVAILABLE else '[Not installed]'}")
    
    if not PDFPLUMBER_AVAILABLE and not PYPDF2_AVAILABLE:
        print("\n[ERROR] No PDF libraries available!")
        print("Install with: pip install pdfplumber PyPDF2")
        return
    
    # Example: Parse a sample formulary PDF
    # In production, this would be a real insurance company PDF URL
    sample_pdfs = [
        # These would be real URLs in production:
        # "https://www.starhealth.in/docs/comprehensive-formulary-2024.pdf",
        # "https://www.icicilombard.com/docs/drug-list.pdf",
        # "https://www.hdfcergo.com/policy-wording/optima-secure-formulary.pdf",
    ]
    
    print("\n>> Sample Formulary Creation:")
    print("Creating sample formulary data structure...")
    
    # Demo with sample data
    sample_formulary = [
        {
            'drug_name': 'Metformin',
            'category': 'Diabetes',
            'covered': True,
            'generic_covered': True,
            'prior_auth': False,
            'tier': 1,
        },
        {
            'drug_name': 'Insulin Glargine',
            'category': 'Diabetes',
            'covered': True,
            'generic_covered': False,
            'prior_auth': True,
            'tier': 3,
        },
        {
            'drug_name': 'Atorvastatin',
            'category': 'Cardiovascular',
            'covered': True,
            'generic_covered': True,
            'prior_auth': False,
            'tier': 1,
        },
        {
            'drug_name': 'Adalimumab',
            'category': 'Immunology',
            'covered': True,
            'generic_covered': False,
            'prior_auth': True,
            'tier': 4,
            'restrictions': True,
        },
    ]
    
    print(f"\n>> Parsed Formulary: {len(sample_formulary)} drugs")
    print(f"\n{'Drug Name':<20} {'Category':<15} {'Tier'} {'Prior Auth'} {'Generic'}")
    print("-" * 65)
    
    for drug in sample_formulary:
        name = drug['drug_name']
        category = drug.get('category', 'N/A')
        tier = drug.get('tier', '-')
        pa = 'Yes' if drug.get('prior_auth') else 'No'
        generic = 'Yes' if drug.get('generic_covered') else 'No'
        
        print(f"{name:<20} {category:<15} {tier:<4} {pa:<11} {generic}")
    
    print("\n" + "="*70)
    print("PDF PARSER FEATURES")
    print("="*70)
    
    print("\n>> Supported Formats:")
    print("  [OK] Text-based PDFs (pdfplumber, PyPDF2)")
    print("  [OK] Structured tables (pdfplumber table extraction)")
    print("  [OK] Image-based PDFs (OCR with pytesseract)")
    print("  [OK] Multi-page documents")
    
    print("\n>> Extracted Information:")
    print("  [OK] Drug names")
    print("  [OK] Therapeutic categories")
    print("  [OK] Coverage status")
    print("  [OK] Prior authorization requirements")
    print("  [OK] Generic availability")
    print("  [OK] Tier information")
    print("  [OK] Quantity limits / restrictions")
    
    print("\n>> Integration:")
    print("  [OK] Automatic table detection")
    print("  [OK] Fallback to text parsing")
    print("  [OK] OCR for scanned documents")
    print("  [OK] Deduplication by drug name")
    print("  [OK] Category inference from context")
    
    print("\n>> Usage Example:")
    print("  parser = PDFFormularyParser()")
    print("  formulary = parser.parse_formulary_from_url(pdf_url)")
    print("  # Returns: [{'drug_name': 'Metformin', 'covered': True, ...}, ...]")
    
    print("\n>> Installation:")
    print("  pip install pdfplumber PyPDF2")
    print("  pip install pytesseract pillow pdf2image  # For OCR")


if __name__ == "__main__":
    demo_pdf_parser()
