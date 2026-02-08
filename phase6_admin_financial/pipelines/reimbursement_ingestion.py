"""
Reimbursement/Billing Code Ingestion Pipeline
=============================================

Converts Jan Aushadhi pricing data into BillingCode entities
with reimbursement amounts for government schemes.

Creates billing codes with:
- Market prices (MRP)
- Subsidized prices (Jan Aushadhi)
- Savings calculations
- Links to insurance plans
"""

import sys
import os
from typing import List, Dict, Tuple, Optional
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ontology.entities import BillingCode, InsurancePlan, DrugMolecule
from phase6_admin_financial.parsers.jan_aushadhi_parser import JanAushadhiParser


class ReimbursementIngestionPipeline:
    """Pipeline for ingesting reimbursement/billing data."""
    
    def __init__(self):
        """Initialize reimbursement ingestion pipeline."""
        self.parser = JanAushadhiParser()
        self.ja_products = []
        self.billing_codes = []
    
    def load_jan_aushadhi_data(self, csv_path: str) -> List[Dict]:
        """
        Load and parse Jan Aushadhi pricing data.
        
        Args:
            csv_path: Path to Jan Aushadhi CSV file
            
        Returns:
            List of parsed product dictionaries
        """
        print(f"[INFO] Loading Jan Aushadhi pricing data...")
        self.ja_products = self.parser.parse_csv(csv_path)
        print(f"[OK] Loaded {len(self.ja_products)} products with pricing\n")
        return self.ja_products
    
    def create_billing_codes(self) -> List[BillingCode]:
        """
        Create BillingCode entities from Jan Aushadhi products.
        
        Each product gets two billing codes:
        1. MRP code (market retail price)
        2. PMBJP code (Jan Aushadhi subsidized price)
        
        Returns:
            List of BillingCode entities
        """
        print("=" * 70)
        print("Creating Billing Codes from Jan Aushadhi Data")
        print("=" * 70 + "\n")
        
        billing_codes = []
        
        for product in self.ja_products:
            # Create MRP billing code (market price)
            if product["mrp"]:
                mrp_code = self._create_mrp_code(product)
                billing_codes.append(mrp_code)
            
            # Create PMBJP billing code (subsidized Jan Aushadhi price)
            if product["jan_aushadhi_price"]:
                pmbjp_code = self._create_pmbjp_code(product)
                billing_codes.append(pmbjp_code)
        
        self.billing_codes = billing_codes
        print(f"[OK] Created {len(billing_codes)} billing codes")
        print(f"   • MRP codes: {len([c for c in billing_codes if c.code_system == 'MRP'])}")
        print(f"   • PMBJP codes: {len([c for c in billing_codes if c.code_system == 'PMBJP'])}")
        
        return billing_codes
    
    def _create_mrp_code(self, product: Dict) -> BillingCode:
        """
        Create MRP (Maximum Retail Price) billing code.
        
        Args:
            product: Parsed Jan Aushadhi product dictionary
            
        Returns:
            BillingCode entity for MRP
        """
        code_id = f"MRP_{product['generic_name']}_{product['strength_raw']}_{product['dosage_form']}".replace(" ", "_")
        
        return BillingCode(
            code=code_id,
            code_system="MRP",
            description=f"{product['product_name']} ({product['generic_name']} {product['strength_raw']}) - Market Retail Price",
            billable_unit=product['dosage_form'].lower(),
            reimbursement_amount_inr=product['mrp'],
            effective_date="2024-01-01",
            metadata={
                "generic_name": product['generic_name'],
                "strength": product['strength_raw'],
                "pack_size": product['pack_size'],
                "manufacturer": product['manufacturer'],
                "price_type": "market_retail_price",
                "scheme": "commercial"
            }
        )
    
    def _create_pmbjp_code(self, product: Dict) -> BillingCode:
        """
        Create PMBJP (Pradhan Mantri Bhartiya Janaushadhi Pariyojana) billing code.
        
        Args:
            product: Parsed Jan Aushadhi product dictionary
            
        Returns:
            BillingCode entity for PMBJP subsidized price
        """
        code_id = f"PMBJP_{product['generic_name']}_{product['strength_raw']}_{product['dosage_form']}".replace(" ", "_")
        
        return BillingCode(
            code=code_id,
            code_system="PMBJP",
            description=f"{product['product_name']} ({product['generic_name']} {product['strength_raw']}) - Jan Aushadhi Subsidized Price",
            billable_unit=product['dosage_form'].lower(),
            reimbursement_amount_inr=product['jan_aushadhi_price'],
            effective_date="2024-01-01",
            metadata={
                "generic_name": product['generic_name'],
                "strength": product['strength_raw'],
                "pack_size": product['pack_size'],
                "manufacturer": product['manufacturer'],
                "price_type": "subsidized",
                "scheme": "PMBJP",
                "mrp": product['mrp'],
                "savings_amount": product['savings_amount'],
                "savings_percentage": product['savings_percentage'],
                "jan_aushadhi_kendra_available": True
            }
        )
    
    def get_billing_codes_for_drug(self, generic_name: str) -> List[BillingCode]:
        """
        Get all billing codes for a specific drug.
        
        Args:
            generic_name: Generic/INN name of drug
            
        Returns:
            List of billing codes for the drug
        """
        return [
            code for code in self.billing_codes
            if code.metadata.get('generic_name', '').lower() == generic_name.lower()
        ]
    
    def get_price_comparison_report(self, generic_name: str) -> Dict:
        """
        Get comprehensive price comparison for a drug.
        
        Args:
            generic_name: Generic/INN name of drug
            
        Returns:
            Dictionary with price comparison data
        """
        codes = self.get_billing_codes_for_drug(generic_name)
        
        if not codes:
            return {"error": f"No billing codes found for {generic_name}"}
        
        mrp_codes = [c for c in codes if c.code_system == "MRP"]
        pmbjp_codes = [c for c in codes if c.code_system == "PMBJP"]
        
        # Calculate average prices
        avg_mrp = sum(c.reimbursement_amount_inr for c in mrp_codes) / len(mrp_codes) if mrp_codes else 0
        avg_pmbjp = sum(c.reimbursement_amount_inr for c in pmbjp_codes) / len(pmbjp_codes) if pmbjp_codes else 0
        avg_savings = avg_mrp - avg_pmbjp
        avg_savings_pct = (avg_savings / avg_mrp * 100) if avg_mrp else 0
        
        return {
            "generic_name": generic_name,
            "total_billing_codes": len(codes),
            "mrp_codes": len(mrp_codes),
            "pmbjp_codes": len(pmbjp_codes),
            "average_mrp": round(avg_mrp, 2),
            "average_pmbjp": round(avg_pmbjp, 2),
            "average_savings": round(avg_savings, 2),
            "savings_percentage": round(avg_savings_pct, 1),
            "formulations": [
                {
                    "code": c.code,
                    "system": c.code_system,
                    "description": c.description,
                    "price": c.reimbursement_amount_inr,
                    "strength": c.metadata.get('strength'),
                    "pack_size": c.metadata.get('pack_size')
                }
                for c in codes
            ]
        }
    
    def get_statistics(self) -> Dict:
        """
        Get summary statistics for billing codes.
        
        Returns:
            Dictionary with statistics
        """
        if not self.billing_codes:
            return {"error": "No billing codes created yet"}
        
        unique_drugs = set(
            code.metadata.get('generic_name')
            for code in self.billing_codes
            if code.metadata.get('generic_name')
        )
        
        mrp_codes = [c for c in self.billing_codes if c.code_system == "MRP"]
        pmbjp_codes = [c for c in self.billing_codes if c.code_system == "PMBJP"]
        
        total_mrp_value = sum(c.reimbursement_amount_inr for c in mrp_codes)
        total_pmbjp_value = sum(c.reimbursement_amount_inr for c in pmbjp_codes)
        total_savings = total_mrp_value - total_pmbjp_value
        savings_pct = (total_savings / total_mrp_value * 100) if total_mrp_value else 0
        
        return {
            "total_billing_codes": len(self.billing_codes),
            "unique_drugs": len(unique_drugs),
            "drug_names": sorted(unique_drugs),
            "mrp_codes": len(mrp_codes),
            "pmbjp_codes": len(pmbjp_codes),
            "total_mrp_value": round(total_mrp_value, 2),
            "total_pmbjp_value": round(total_pmbjp_value, 2),
            "total_savings": round(total_savings, 2),
            "savings_percentage": round(savings_pct, 1)
        }
    
    def export_report(self, output_path: Optional[str] = None):
        """
        Export comprehensive reimbursement report.
        
        Args:
            output_path: Optional path to save report
        """
        stats = self.get_statistics()
        
        if "error" in stats:
            print(f"[ERROR] {stats['error']}")
            return
        
        report = f"""
================================================================
      REIMBURSEMENT & BILLING CODE REPORT
        Jan Aushadhi (PMBJP) Pricing Data
================================================================

>> Billing Code Statistics:
   • Total Billing Codes: {stats['total_billing_codes']}
   • Unique Generic Drugs: {stats['unique_drugs']}
   • MRP Codes (Market Price): {stats['mrp_codes']}
   • PMBJP Codes (Subsidized): {stats['pmbjp_codes']}

>> Price Impact:
   • Total MRP Value: Rs.{stats['total_mrp_value']:,.2f}
   • Total PMBJP Value: Rs.{stats['total_pmbjp_value']:,.2f}
   • Total Patient Savings: Rs.{stats['total_savings']:,.2f}
   • Average Savings: {stats['savings_percentage']}%

>> Drugs with Reimbursement Codes ({stats['unique_drugs']}):
"""
        
        for drug in stats['drug_names'][:15]:
            report += f"   • {drug}\n"
        
        if len(stats['drug_names']) > 15:
            report += f"   ... and {len(stats['drug_names']) - 15} more\n"
        
        report += """
[OK] Benefits:
   • Patients save ~60% on essential medicines
   • Available at 9,000+ Jan Aushadhi Kendras across India
   • Quality generic medicines at affordable prices
   • Reduces out-of-pocket healthcare expenses
"""
        
        print(report)
        
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"📄 Report saved to: {output_path}")


def run_reimbursement_ingestion(csv_path: str = "data/raw/jan_aushadhi_sample.csv"):
    """
    Run complete reimbursement/billing code ingestion pipeline.
    
    Args:
        csv_path: Path to Jan Aushadhi CSV file
        
    Returns:
        Tuple of (pipeline, billing_codes, products)
    """
    pipeline = ReimbursementIngestionPipeline()
    
    # Load Jan Aushadhi data
    products = pipeline.load_jan_aushadhi_data(csv_path)
    
    # Create billing codes
    billing_codes = pipeline.create_billing_codes()
    
    # Export report
    print()
    pipeline.export_report()
    
    return pipeline, billing_codes, products


if __name__ == "__main__":
    print("=" * 70)
    print("Reimbursement & Billing Code Ingestion")
    print("=" * 70 + "\n")
    
    # Run ingestion
    pipeline, billing_codes, products = run_reimbursement_ingestion()
    
    # Test price comparison
    print("\n" + "=" * 70)
    print("Sample Price Comparisons")
    print("=" * 70 + "\n")
    
    test_drugs = ["Metformin", "Atorvastatin", "Amlodipine"]
    
    for drug in test_drugs:
        comparison = pipeline.get_price_comparison_report(drug)
        
        if "error" not in comparison:
            print(f">> {drug}:")
            print(f"   Billing Codes: {comparison['total_billing_codes']}")
            print(f"   Average MRP: ₹{comparison['average_mrp']}")
            print(f"   Average PMBJP: ₹{comparison['average_pmbjp']}")
            print(f"   Savings: ₹{comparison['average_savings']} ({comparison['savings_percentage']}%)")
            print(f"   Formulations:")
            for form in comparison['formulations'][:4]:  # Show first 4
                print(f"      • {form['system']}: {form['strength']} @ ₹{form['price']}")
            print()
