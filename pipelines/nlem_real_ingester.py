"""
NLEM 2022 Real Data Ingester
=============================

Downloads and parses actual NLEM 2022 list from Indian government sources.

Data source: Ministry of Health & Family Welfare
URL: https://cdsco.gov.in/opencms/opencms/en/Drugs/National-List-of-Essential-Medicines/

Expected: 400+ essential medicines
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import pandas as pd
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
import json
import re

# Import ontology
from ontology.entities import IndiaContext
from phase1_resolution.rxnorm_client import RxNormClient


@dataclass
class NLEMDrug:
    """NLEM drug entry from real data."""
    inn_name: str
    category: str
    dosage_forms: List[str]
    strengths: Optional[List[str]] = None
    section: Optional[str] = None


class NLEMRealIngester:
    """
    Ingester for real NLEM 2022 data.
    
    Downloads NLEM list and creates IndiaContext entities.
    """
    
    def __init__(self):
        """Initialize ingester."""
        self.rxnorm_client = RxNormClient()
        self.nlem_urls = {
            # Official NLEM 2022 sources
            "cdsco_pdf": "https://cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2018/UploadPublic_NoticesFiles/NLEM2022.pdf",
            "mohfw_excel": "https://main.mohfw.gov.in/sites/default/files/NLEM%2C%202022.xlsx",
            # Backup: NLEM website
            "nlem_website": "https://cdsco.gov.in/opencms/opencms/en/Drugs/National-List-of-Essential-Medicines/"
        }
    
    def download_nlem_2022(self, format: str = "excel") -> Optional[str]:
        """
        Download NLEM 2022 list.
        
        Args:
            format: 'excel' or 'pdf'
        
        Returns:
            Path to downloaded file, or None if failed
        """
        print(f"Downloading NLEM 2022 ({format})...")
        
        if format == "excel":
            url = self.nlem_urls["mohfw_excel"]
            filename = "nlem_2022.xlsx"
        else:
            url = self.nlem_urls["cdsco_pdf"]
            filename = "nlem_2022.pdf"
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Save file
            filepath = os.path.join("data", "raw", filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            print(f"✅ Downloaded: {filepath} ({len(response.content)} bytes)")
            return filepath
        
        except Exception as e:
            print(f"❌ Download failed: {e}")
            print(f"   URL: {url}")
            print("\nNOTE: NLEM data may require manual download from:")
            print("   https://cdsco.gov.in/opencms/opencms/en/Drugs/National-List-of-Essential-Medicines/")
            return None
    
    def parse_nlem_file(self, filepath: str) -> List[NLEMDrug]:
        """
        Parse NLEM Excel/PDF/CSV file.
        
        Args:
            filepath: Path to NLEM file
        
        Returns:
            List of NLEMDrug objects
        """
        print(f"Parsing NLEM file: {filepath}")
        
        if filepath.endswith('.xlsx'):
            return self._parse_excel(filepath)
        elif filepath.endswith('.csv'):
            return self._parse_csv(filepath)
        elif filepath.endswith('.pdf'):
            return self._parse_pdf(filepath)
        else:
            raise ValueError(f"Unsupported file format: {filepath}")
    
    def _parse_csv(self, filepath: str) -> List[NLEMDrug]:
        """Parse NLEM CSV file (same structure as Excel)."""
        try:
            # Read CSV file
            df = pd.read_csv(filepath)
            
            drugs = []
            for _, row in df.iterrows():
                try:
                    inn_name = str(row.get('INN Name', row.get('Medicine', ''))).strip()
                    if not inn_name or inn_name.lower() in ['nan', 'none', '']:
                        continue
                    
                    category = str(row.get('Category', row.get('Section', ''))).strip()
                    
                    # Parse dosage forms
                    dosage_forms_str = str(row.get('Dosage Forms', row.get('Formulation', ''))).strip()
                    dosage_forms = [f.strip() for f in dosage_forms_str.split(',') if f.strip()]
                    
                    # Parse strengths
                    strengths_str = str(row.get('Strengths', row.get('Strength', ''))).strip()
                    strengths = [s.strip() for s in strengths_str.split(';') if s.strip()] if strengths_str and strengths_str != 'nan' else None
                    
                    drug = NLEMDrug(
                        inn_name=inn_name.lower(),
                        category=category,
                        dosage_forms=dosage_forms if dosage_forms else ['tablet'],
                        strengths=strengths
                    )
                    drugs.append(drug)
                
                except Exception as e:
                    print(f"Warning: Skipping row due to error: {e}")
                    continue
            
            print(f"✅ Parsed {len(drugs)} drugs from CSV")
            return drugs
        
        except Exception as e:
            print(f"❌ CSV parsing failed: {e}")
            return []
    
    def _parse_excel(self, filepath: str) -> List[NLEMDrug]:
        """Parse NLEM Excel file."""
        try:
            # Read Excel file
            df = pd.read_excel(filepath, sheet_name=0)
            
            # Expected columns: INN Name, Category, Dosage Forms, Strengths, etc.
            # Actual structure may vary - adapt as needed
            
            drugs = []
            for _, row in df.iterrows():
                try:
                    inn_name = str(row.get('INN Name', row.get('Medicine', ''))).strip()
                    if not inn_name or inn_name.lower() in ['nan', 'none', '']:
                        continue
                    
                    category = str(row.get('Category', row.get('Section', ''))).strip()
                    
                    # Parse dosage forms
                    dosage_forms_str = str(row.get('Dosage Forms', row.get('Formulation', ''))).strip()
                    dosage_forms = [f.strip() for f in dosage_forms_str.split(',') if f.strip()]
                    
                    # Parse strengths
                    strengths_str = str(row.get('Strengths', row.get('Strength', ''))).strip()
                    strengths = [s.strip() for s in strengths_str.split(',') if s.strip()] if strengths_str else None
                    
                    drug = NLEMDrug(
                        inn_name=inn_name.lower(),
                        category=category,
                        dosage_forms=dosage_forms if dosage_forms else ['tablet'],
                        strengths=strengths
                    )
                    drugs.append(drug)
                
                except Exception as e:
                    print(f"Warning: Skipping row due to error: {e}")
                    continue
            
            print(f"✅ Parsed {len(drugs)} drugs from Excel")
            return drugs
        
        except Exception as e:
            print(f"❌ Excel parsing failed: {e}")
            return []
    
    def _parse_pdf(self, filepath: str) -> List[NLEMDrug]:
        """Parse NLEM PDF file using Phase 4b PDF parser."""
        try:
            import pdfplumber
            
            drugs = []
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    
                    # Parse drug entries (format varies)
                    # This is a simplified parser - actual NLEM PDF structure may differ
                    lines = text.split('\n')
                    
                    for line in lines:
                        # Look for drug names (INN)
                        # Skip headers, page numbers, etc.
                        if len(line) < 5 or any(word in line.lower() for word in ['section', 'page', 'nlem', 'medicine']):
                            continue
                        
                        # Try to extract drug name
                        match = re.match(r'^([A-Za-z\s\-]+)', line)
                        if match:
                            inn_name = match.group(1).strip().lower()
                            
                            # Basic categorization from section headers
                            # (In real PDF, section is determined by context)
                            drug = NLEMDrug(
                                inn_name=inn_name,
                                category="Unknown",
                                dosage_forms=['tablet']
                            )
                            drugs.append(drug)
            
            print(f"✅ Parsed {len(drugs)} drugs from PDF")
            return drugs
        
        except Exception as e:
            print(f"❌ PDF parsing failed: {e}")
            print("TIP: Install pdfplumber: pip install pdfplumber")
            return []
    
    def create_india_contexts(self, drugs: List[NLEMDrug]) -> List[IndiaContext]:
        """
        Create IndiaContext entities from NLEM drugs.
        
        Maps INN names to RxCUI using RxNorm API.
        
        Args:
            drugs: List of NLEM drugs
        
        Returns:
            List of IndiaContext entities
        """
        print(f"\nMapping {len(drugs)} drugs to RxCUI...")
        
        contexts = []
        mapped = 0
        failed = []
        
        for i, drug in enumerate(drugs):
            if (i + 1) % 50 == 0:
                print(f"  Progress: {i + 1}/{len(drugs)} ({mapped} mapped)")
            
            try:
                # Get RxCUI from RxNorm
                result = self.rxnorm_client.get_rxcui(drug.inn_name)
                
                if result and result.rxcui:
                    context = IndiaContext(
                        context_id=f"{result.rxcui}_INDIA",
                        drug_rxcui=result.rxcui,
                        is_on_nlem=True,
                        nlem_year=2022,
                        nlem_category=drug.category,
                        cost_inr_per_month=None,  # Will be filled by Jan Aushadhi scraper
                        generic_available=True,
                        common_brands=[]
                    )
                    contexts.append(context)
                    mapped += 1
                else:
                    failed.append(drug.inn_name)
            
            except Exception as e:
                print(f"Warning: Failed to map {drug.inn_name}: {e}")
                failed.append(drug.inn_name)
        
        print(f"\n✅ Mapped {mapped}/{len(drugs)} drugs ({mapped/len(drugs)*100:.1f}%)")
        
        if failed:
            print(f"❌ Failed to map {len(failed)} drugs:")
            for name in failed[:10]:
                print(f"   - {name}")
            if len(failed) > 10:
                print(f"   ... and {len(failed) - 10} more")
        
        return contexts
    
    def save_contexts(self, contexts: List[IndiaContext], output_file: str):
        """Save IndiaContext entities to JSON."""
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        # Convert to dict
        data = []
        for context in contexts:
            data.append({
                "drug_rxcui": context.drug_rxcui,
                "is_on_nlem": context.is_on_nlem,
                "nlem_year": context.nlem_year,
                "nlem_category": context.nlem_category,
                "cost_inr_per_month": context.cost_inr_per_month,
                "generic_available": context.generic_available,
                "common_brands": context.common_brands
            })
        
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✅ Saved {len(data)} IndiaContext entities to {output_file}")


# Demo usage
if __name__ == "__main__":
    ingester = NLEMRealIngester()
    
    print("=" * 80)
    print("NLEM 2022 Real Data Ingester")
    print("=" * 80)
    
    print("\nThis ingester will:")
    print("1. Download NLEM 2022 list from MoHFW/CDSCO")
    print("2. Parse Excel/PDF file")
    print("3. Map INN names to RxCUI (RxNorm API)")
    print("4. Create IndiaContext entities")
    print("5. Save to data/ingested/nlem_2022.json")
    
    print("\n" + "=" * 80)
    print("Data Sources:")
    print("=" * 80)
    for name, url in ingester.nlem_urls.items():
        print(f"  {name}: {url}")
    
    print("\n" + "=" * 80)
    print("Usage:")
    print("=" * 80)
    print("""
# Download NLEM 2022
ingester = NLEMRealIngester()
nlem_file = ingester.download_nlem_2022(format='excel')

# Parse file
drugs = ingester.parse_nlem_file(nlem_file)
print(f"Parsed {len(drugs)} drugs")

# Create IndiaContext entities (with RxCUI mapping)
contexts = ingester.create_india_contexts(drugs)

# Save
ingester.save_contexts(contexts, 'data/ingested/nlem_2022.json')
""")
    
    print("\n" + "=" * 80)
    print("Note: Manual Download")
    print("=" * 80)
    print("""
If automated download fails, manually download NLEM 2022 from:
https://cdsco.gov.in/opencms/opencms/en/Drugs/National-List-of-Essential-Medicines/

Save to: data/raw/nlem_2022.xlsx

Then run:
drugs = ingester.parse_nlem_file('data/raw/nlem_2022.xlsx')
""")
