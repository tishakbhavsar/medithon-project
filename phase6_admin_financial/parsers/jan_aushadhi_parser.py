"""
Jan Aushadhi Parser - Pradhan Mantri Bhartiya Janaushadhi Pariyojana
====================================================================

Parses Jan Aushadhi pricing data to create billing codes with
subsidized generic drug prices.

Jan Aushadhi is the Government of India's scheme to provide quality
generic medicines at affordable prices through dedicated stores
(Jan Aushadhi Kendras).
"""

import pandas as pd
from typing import List, Dict, Optional
from pathlib import Path
import re


class JanAushadhiParser:
    """Parser for Jan Aushadhi (PMBJP) pricing data."""
    
    def __init__(self):
        """Initialize Jan Aushadhi parser."""
        self.scheme_name = "Pradhan Mantri Bhartiya Janaushadhi Pariyojana"
        self.scheme_id = "PMBJP"
    
    def parse_csv(self, csv_path: str) -> List[Dict]:
        """
        Parse Jan Aushadhi CSV file into structured drug pricing records.
        
        Args:
            csv_path: Path to Jan Aushadhi CSV file
            
        Returns:
            List of dictionaries with drug pricing information
        """
        csv_path = Path(csv_path)
        if not csv_path.exists():
            raise FileNotFoundError(f"Jan Aushadhi CSV not found: {csv_path}")
        
        df = pd.read_csv(csv_path)
        
        # Validate required columns
        required_cols = ["Product Name", "Generic Name", "Dosage Form", "Strength", 
                        "Pack Size", "MRP", "Jan Aushadhi Price", "Manufacturer"]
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
        
        print(f"[OK] Parsed {len(drugs)} Jan Aushadhi products")
        return drugs
    
    def _parse_row(self, row: pd.Series, idx: int) -> Optional[Dict]:
        """
        Parse a single row of Jan Aushadhi data.
        
        Args:
            row: Pandas Series representing one product
            idx: Row index for error reporting
            
        Returns:
            Dictionary with structured pricing data
        """
        generic_name = str(row["Generic Name"]).strip()
        
        # Skip empty or invalid rows
        if not generic_name or generic_name.lower() in ["nan", "none", ""]:
            return None
        
        # Parse prices
        mrp = self._parse_price(row["MRP"])
        jan_aushadhi_price = self._parse_price(row["Jan Aushadhi Price"])
        
        # Calculate savings
        savings_amount = mrp - jan_aushadhi_price if (mrp and jan_aushadhi_price) else 0
        savings_percentage = (savings_amount / mrp * 100) if mrp else 0
        
        # Parse strength
        strength_raw = str(row["Strength"]).strip()
        strength, unit = self._parse_strength(strength_raw)
        
        # Parse pack size
        pack_size = self._parse_pack_size(row["Pack Size"])
        
        return {
            "product_name": str(row["Product Name"]).strip(),
            "generic_name": generic_name,
            "dosage_form": str(row["Dosage Form"]).strip(),
            "strength_raw": strength_raw,
            "strength_value": strength,
            "strength_unit": unit,
            "pack_size": pack_size,
            "mrp": mrp,
            "jan_aushadhi_price": jan_aushadhi_price,
            "savings_amount": round(savings_amount, 2),
            "savings_percentage": round(savings_percentage, 1),
            "manufacturer": str(row["Manufacturer"]).strip(),
            "scheme": self.scheme_id,
            "row_index": idx
        }
    
    def _parse_price(self, price_value) -> Optional[float]:
        """
        Parse price value to float.
        
        Args:
            price_value: Price as string or number
            
        Returns:
            Price as float, or None if invalid
        """
        try:
            if pd.isna(price_value):
                return None
            
            # Remove currency symbols and commas
            price_str = str(price_value).replace("₹", "").replace(",", "").strip()
            return float(price_str)
        except (ValueError, AttributeError):
            return None
    
    def _parse_strength(self, strength_str: str) -> tuple[Optional[float], Optional[str]]:
        """
        Parse strength into value and unit.
        
        Examples:
            "50mg" -> (50.0, "mg")
            "100IU/ml" -> (100.0, "IU/ml")
            "5mg" -> (5.0, "mg")
            
        Args:
            strength_str: Strength string
            
        Returns:
            Tuple of (value, unit)
        """
        if not strength_str or strength_str.lower() in ["nan", "none"]:
            return None, None
        
        # Extract numeric value
        match = re.match(r'([\d.]+)([a-zA-Z/]+)', strength_str)
        if match:
            value = float(match.group(1))
            unit = match.group(2)
            return value, unit
        
        return None, strength_str
    
    def _parse_pack_size(self, pack_value) -> Optional[int]:
        """
        Parse pack size to integer.
        
        Args:
            pack_value: Pack size as string or number
            
        Returns:
            Pack size as integer
        """
        try:
            if pd.isna(pack_value):
                return None
            return int(pack_value)
        except (ValueError, TypeError):
            return None
    
    def get_generic_names(self, drugs: List[Dict]) -> List[str]:
        """Get unique generic names from parsed drugs."""
        names = set(drug["generic_name"] for drug in drugs)
        return sorted(names)
    
    def get_by_generic(self, drugs: List[Dict], generic_name: str) -> List[Dict]:
        """Filter drugs by generic name."""
        return [drug for drug in drugs if drug["generic_name"].lower() == generic_name.lower()]
    
    def get_price_comparison(self, drugs: List[Dict], generic_name: str) -> Dict:
        """
        Get price comparison for a generic drug.
        
        Args:
            drugs: List of parsed drug dictionaries
            generic_name: Generic name to analyze
            
        Returns:
            Dictionary with price statistics
        """
        matching = self.get_by_generic(drugs, generic_name)
        
        if not matching:
            return {"error": f"No data found for {generic_name}"}
        
        mrp_prices = [d["mrp"] for d in matching if d["mrp"]]
        ja_prices = [d["jan_aushadhi_price"] for d in matching if d["jan_aushadhi_price"]]
        savings = [d["savings_amount"] for d in matching if d["savings_amount"]]
        
        return {
            "generic_name": generic_name,
            "formulations": len(matching),
            "avg_mrp": round(sum(mrp_prices) / len(mrp_prices), 2) if mrp_prices else 0,
            "avg_jan_aushadhi": round(sum(ja_prices) / len(ja_prices), 2) if ja_prices else 0,
            "avg_savings": round(sum(savings) / len(savings), 2) if savings else 0,
            "max_mrp": max(mrp_prices) if mrp_prices else 0,
            "min_jan_aushadhi": min(ja_prices) if ja_prices else 0,
            "products": [{"product": d["product_name"], 
                         "strength": d["strength_raw"],
                         "mrp": d["mrp"],
                         "ja_price": d["jan_aushadhi_price"]} 
                        for d in matching]
        }
    
    def get_statistics(self, drugs: List[Dict]) -> Dict:
        """
        Get summary statistics for parsed Jan Aushadhi data.
        
        Returns:
            Dictionary with statistics
        """
        generic_names = self.get_generic_names(drugs)
        
        # Calculate overall savings
        total_mrp = sum(d["mrp"] for d in drugs if d["mrp"])
        total_ja = sum(d["jan_aushadhi_price"] for d in drugs if d["jan_aushadhi_price"])
        total_savings = total_mrp - total_ja
        avg_savings_pct = (total_savings / total_mrp * 100) if total_mrp else 0
        
        # Dosage form distribution
        dosage_forms = {}
        for drug in drugs:
            form = drug["dosage_form"]
            dosage_forms[form] = dosage_forms.get(form, 0) + 1
        
        return {
            "total_products": len(drugs),
            "unique_generics": len(generic_names),
            "generic_names": generic_names,
            "total_mrp_value": round(total_mrp, 2),
            "total_jan_aushadhi_value": round(total_ja, 2),
            "total_savings": round(total_savings, 2),
            "average_savings_percentage": round(avg_savings_pct, 1),
            "dosage_forms": dosage_forms,
            "scheme": self.scheme_name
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
     JAN AUSHADHI (PMBJP) PRICING SUMMARY
================================================================

>> Overall Statistics:
   • Total Products: {stats['total_products']}
   • Unique Generic Drugs: {stats['unique_generics']}
   • Average Savings: {stats['average_savings_percentage']}%

>> Price Comparison:
   • Total MRP Value: Rs.{stats['total_mrp_value']:,.2f}
   • Jan Aushadhi Price: Rs.{stats['total_jan_aushadhi_value']:,.2f}
   • Total Savings: Rs.{stats['total_savings']:,.2f}

>> Dosage Forms:
"""
        
        for form, count in sorted(stats['dosage_forms'].items(), key=lambda x: -x[1]):
            summary += f"   • {form}: {count} products\n"
        
        summary += f"\n>> Generic Drugs Available ({stats['unique_generics']}):\n"
        for name in stats['generic_names'][:15]:  # Show first 15
            summary += f"   • {name}\n"
        
        if len(stats['generic_names']) > 15:
            summary += f"   ... and {len(stats['generic_names']) - 15} more\n"
        
        print(summary)
        
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(summary)
            print(f"📄 Summary saved to: {output_path}")


def parse_jan_aushadhi_csv(csv_path: str) -> List[Dict]:
    """
    Convenience function to parse Jan Aushadhi CSV.
    
    Args:
        csv_path: Path to Jan Aushadhi CSV file
        
    Returns:
        List of parsed drug pricing dictionaries
    """
    parser = JanAushadhiParser()
    return parser.parse_csv(csv_path)


if __name__ == "__main__":
    # Test the parser
    import sys
    
    csv_path = "data/raw/jan_aushadhi_sample.csv"
    
    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
    
    print(f"📖 Parsing Jan Aushadhi CSV: {csv_path}\n")
    
    parser = JanAushadhiParser()
    drugs = parser.parse_csv(csv_path)
    
    print(f"\n[OK] Successfully parsed {len(drugs)} products")
    
    # Show sample
    if drugs:
        print("\n>> Sample Product Record:")
        print("-" * 60)
        sample = drugs[0]
        for key, value in sample.items():
            print(f"  {key}: {value}")
    
    # Show statistics
    parser.export_summary(drugs)
    
    # Show price comparison for a sample drug
    if drugs:
        print("\n" + "=" * 60)
        print("Price Comparison Example: Metformin")
        print("=" * 60)
        comparison = parser.get_price_comparison(drugs, "Metformin")
        if "error" not in comparison:
            print(f"Generic: {comparison['generic_name']}")
            print(f"Formulations: {comparison['formulations']}")
            print(f"Average MRP: ₹{comparison['avg_mrp']}")
            print(f"Average Jan Aushadhi Price: ₹{comparison['avg_jan_aushadhi']}")
            print(f"Average Savings: ₹{comparison['avg_savings']}")
            print(f"\nProducts:")
            for prod in comparison['products']:
                print(f"  • {prod['product']} {prod['strength']}: ₹{prod['mrp']} → ₹{prod['ja_price']}")
