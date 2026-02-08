"""
NLEM Parser - National List of Essential Medicines
==================================================

Parses NLEM 2022 CSV data into structured format for ingestion
into the knowledge graph as insurance coverage entities.

The NLEM (National List of Essential Medicines) is India's official
list of essential medicines that must be available in public health
facilities and are covered by government health schemes like CGHS,
PM-JAY, and state health insurance.
"""

import pandas as pd
from typing import List, Dict, Optional
from pathlib import Path
import re


class NLEMParser:
    """Parser for National List of Essential Medicines (NLEM) data."""
    
    def __init__(self, nlem_version: str = "2022"):
        """
        Initialize NLEM parser.
        
        Args:
            nlem_version: Version year of NLEM (default: "2022")
        """
        self.nlem_version = nlem_version
    
    def parse_csv(self, csv_path: str) -> List[Dict]:
        """
        Parse NLEM CSV file into structured drug records.
        
        Args:
            csv_path: Path to NLEM CSV file
            
        Returns:
            List of dictionaries with drug information
        """
        csv_path = Path(csv_path)
        if not csv_path.exists():
            raise FileNotFoundError(f"NLEM CSV not found: {csv_path}")
        
        df = pd.read_csv(csv_path)
        
        # Validate required columns
        required_cols = ["INN Name", "Category", "Dosage Forms", "Strengths", "Section"]
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns: {missing_cols}")
        
        drugs = []
        for idx, row in df.iterrows():
            try:
                drug = self._parse_row(row, idx)
                if drug:
                    drugs.append(drug)
            except Exception as e:
                print(f"[WARN] Failed to parse row {idx}: {e}")
                continue
        
        print(f"[OK] Parsed {len(drugs)} drugs from NLEM {self.nlem_version}")
        return drugs
    
    def _parse_row(self, row: pd.Series, idx: int) -> Optional[Dict]:
        """
        Parse a single row of NLEM data.
        
        Args:
            row: Pandas Series representing one drug
            idx: Row index for error reporting
            
        Returns:
            Dictionary with structured drug data
        """
        inn_name = str(row["INN Name"]).strip()
        
        # Skip empty or invalid rows
        if not inn_name or inn_name.lower() in ["nan", "none", ""]:
            return None
        
        # Parse dosage forms (comma-separated or semicolon-separated)
        dosage_forms_raw = str(row["Dosage Forms"])
        dosage_forms = self._parse_list_field(dosage_forms_raw)
        
        # Parse strengths (comma-separated or semicolon-separated)
        strengths_raw = str(row["Strengths"])
        strengths = self._parse_list_field(strengths_raw)
        
        # Extract section number from "Section 10" format
        section_raw = str(row["Section"])
        section_number = self._extract_section_number(section_raw)
        
        return {
            "inn_name": inn_name,
            "category": str(row["Category"]).strip(),
            "dosage_forms": dosage_forms,
            "strengths": strengths,
            "section": section_raw,
            "section_number": section_number,
            "essential": True,
            "nlem_year": self.nlem_version,
            "source": f"NLEM_{self.nlem_version}",
            "row_index": idx
        }
    
    def _parse_list_field(self, field_value: str) -> List[str]:
        """
        Parse comma or semicolon separated field into list.
        
        Args:
            field_value: String with separated values
            
        Returns:
            List of cleaned values
        """
        if not field_value or field_value.lower() in ["nan", "none"]:
            return []
        
        # Try semicolon first, then comma
        if ";" in field_value:
            items = field_value.split(";")
        else:
            items = field_value.split(",")
        
        # Clean and filter
        return [item.strip() for item in items if item.strip()]
    
    def _extract_section_number(self, section_str: str) -> Optional[int]:
        """
        Extract numeric section number from "Section 10" format.
        
        Args:
            section_str: Section string (e.g., "Section 10")
            
        Returns:
            Section number as integer, or None if not found
        """
        match = re.search(r'Section\s+(\d+)', section_str, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return None
    
    def get_categories(self, drugs: List[Dict]) -> List[str]:
        """Get unique categories from parsed drugs."""
        categories = set(drug["category"] for drug in drugs)
        return sorted(categories)
    
    def get_by_category(self, drugs: List[Dict], category: str) -> List[Dict]:
        """Filter drugs by category."""
        return [drug for drug in drugs if drug["category"].lower() == category.lower()]
    
    def get_by_section(self, drugs: List[Dict], section_number: int) -> List[Dict]:
        """Filter drugs by section number."""
        return [drug for drug in drugs if drug["section_number"] == section_number]
    
    def get_statistics(self, drugs: List[Dict]) -> Dict:
        """
        Get summary statistics for parsed NLEM data.
        
        Returns:
            Dictionary with statistics
        """
        categories = self.get_categories(drugs)
        
        # Count drugs per category
        category_counts = {}
        for cat in categories:
            category_counts[cat] = len(self.get_by_category(drugs, cat))
        
        # Count dosage forms
        all_forms = []
        for drug in drugs:
            all_forms.extend(drug["dosage_forms"])
        unique_forms = set(all_forms)
        
        return {
            "total_drugs": len(drugs),
            "total_categories": len(categories),
            "categories": categories,
            "category_counts": category_counts,
            "unique_dosage_forms": len(unique_forms),
            "dosage_forms": sorted(unique_forms),
            "nlem_version": self.nlem_version
        }
    
    def export_summary(self, drugs: List[Dict], output_path: Optional[str] = None):
        """
        Export summary statistics to console or file.
        
        Args:
            drugs: List of parsed drug dictionaries
            output_path: Optional path to save summary
        """
        stats = self.get_statistics(drugs)
        
        summary = f"""
================================================================
           NLEM {stats['nlem_version']} PARSING SUMMARY
================================================================

>> Overall Statistics:
   • Total Drugs: {stats['total_drugs']}
   • Total Categories: {stats['total_categories']}
   • Unique Dosage Forms: {stats['unique_dosage_forms']}

>> Drug Categories ({stats['total_categories']}):
"""
        
        for cat, count in sorted(stats['category_counts'].items(), key=lambda x: -x[1]):
            summary += f"   • {cat}: {count} drugs\n"
        
        summary += f"\n💊 Dosage Forms ({stats['unique_dosage_forms']}):\n"
        for form in stats['dosage_forms'][:10]:  # Show first 10
            summary += f"   • {form}\n"
        
        if len(stats['dosage_forms']) > 10:
            summary += f"   ... and {len(stats['dosage_forms']) - 10} more\n"
        
        print(summary)
        
        if output_path:
            with open(output_path, "w") as f:
                f.write(summary)
            print(f"📄 Summary saved to: {output_path}")


def parse_nlem_csv(csv_path: str, nlem_version: str = "2022") -> List[Dict]:
    """
    Convenience function to parse NLEM CSV.
    
    Args:
        csv_path: Path to NLEM CSV file
        nlem_version: NLEM version year
        
    Returns:
        List of parsed drug dictionaries
    """
    parser = NLEMParser(nlem_version=nlem_version)
    return parser.parse_csv(csv_path)


if __name__ == "__main__":
    # Test the parser
    import sys
    
    csv_path = "data/raw/nlem_2022_sample.csv"
    
    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
    
    print(f"📖 Parsing NLEM CSV: {csv_path}\n")
    
    parser = NLEMParser(nlem_version="2022")
    drugs = parser.parse_csv(csv_path)
    
    print(f"\n[OK] Successfully parsed {len(drugs)} drugs")
    
    # Show sample
    if drugs:
        print("\n>> Sample Drug Record:")
        print("-" * 60)
        sample = drugs[0]
        for key, value in sample.items():
            print(f"  {key}: {value}")
    
    # Show statistics
    parser.export_summary(drugs)
