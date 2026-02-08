"""
NLEM Ingestion Pipeline
=======================

Converts NLEM (National List of Essential Medicines) data into
insurance coverage entities for government health schemes.

Creates InsurancePlan entities for:
- CGHS (Central Government Health Scheme)
- PM-JAY (Pradhan Mantri Jan Arogya Yojana)
- State Health Schemes

All NLEM drugs are covered by these schemes with no prior authorization required.
"""

import sys
import os
from typing import List, Dict, Tuple
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from ontology.entities import InsurancePlan, DrugMolecule
from phase6_admin_financial.parsers.nlem_parser import NLEMParser


class NLEMIngestionPipeline:
    """Pipeline for ingesting NLEM data as insurance coverage."""
    
    def __init__(self, nlem_version: str = "2022"):
        """
        Initialize NLEM ingestion pipeline.
        
        Args:
            nlem_version: NLEM version year
        """
        self.nlem_version = nlem_version
        self.parser = NLEMParser(nlem_version=nlem_version)
        self.nlem_drugs = []
    
    def load_nlem_data(self, csv_path: str) -> List[Dict]:
        """
        Load and parse NLEM CSV data.
        
        Args:
            csv_path: Path to NLEM CSV file
            
        Returns:
            List of parsed drug dictionaries
        """
        print(f"[INFO] Loading NLEM {self.nlem_version} data...")
        self.nlem_drugs = self.parser.parse_csv(csv_path)
        print(f"[OK] Loaded {len(self.nlem_drugs)} essential medicines\n")
        return self.nlem_drugs
    
    def create_cghs_plan(self) -> InsurancePlan:
        """
        Create CGHS (Central Government Health Scheme) insurance plan.
        
        CGHS covers all NLEM drugs with no prior authorization.
        Beneficiaries: Central government employees and pensioners.
        """
        formulary = [drug["inn_name"] for drug in self.nlem_drugs]
        
        cghs = InsurancePlan(
            plan_id=f"CGHS_{self.nlem_version}",
            plan_name="Central Government Health Scheme",
            plan_type="government",
            country="India",
            coverage_tier="comprehensive",
            formulary_list=formulary,
            metadata={
                "eligibility_criteria": "Central government employees and pensioners",
                "copay_percentage": 0.0,
                "annual_limit_inr": None,
                "prior_auth_required": False,
                "website": "https://cghs.gov.in/",
                "nlem_based": True,
                "nlem_version": self.nlem_version
            }
        )
        
        print(f"[OK] Created CGHS plan covering {len(formulary)} drugs")
        return cghs
    
    def create_pmjay_plan(self) -> InsurancePlan:
        """
        Create PM-JAY (Ayushman Bharat) insurance plan.
        
        PM-JAY covers all NLEM drugs as part of health benefit packages.
        Beneficiaries: Bottom 40% of Indian population (500M+ people).
        """
        formulary = [drug["inn_name"] for drug in self.nlem_drugs]
        
        pmjay = InsurancePlan(
            plan_id=f"PMJAY_{self.nlem_version}",
            plan_name="Pradhan Mantri Jan Arogya Yojana (Ayushman Bharat)",
            plan_type="government",
            country="India",
            coverage_tier="basic",
            formulary_list=formulary,
            metadata={
                "eligibility_criteria": "Socio-Economic Caste Census (SECC) eligible families",
                "copay_percentage": 0.0,
                "annual_limit_inr": 500000,
                "prior_auth_required": False,
                "website": "https://pmjay.gov.in/",
                "nlem_based": True,
                "nlem_version": self.nlem_version,
                "beneficiaries": "500M+ people"
            }
        )
        
        print(f"[OK] Created PM-JAY plan covering {len(formulary)} drugs")
        return pmjay
    
    def create_echs_plan(self) -> InsurancePlan:
        """
        Create ECHS (Ex-Servicemen Health Scheme) insurance plan.
        
        ECHS covers all NLEM drugs for defense personnel.
        Beneficiaries: Ex-servicemen and their dependents.
        """
        formulary = [drug["inn_name"] for drug in self.nlem_drugs]
        
        echs = InsurancePlan(
            plan_id=f"ECHS_{self.nlem_version}",
            plan_name="Ex-Servicemen Contributory Health Scheme",
            plan_type="government",
            country="India",
            coverage_tier="comprehensive",
            formulary_list=formulary,
            metadata={
                "eligibility_criteria": "Ex-servicemen and dependents",
                "copay_percentage": 0.0,
                "annual_limit_inr": None,
                "prior_auth_required": False,
                "website": "https://echs.gov.in/",
                "nlem_based": True,
                "nlem_version": self.nlem_version
            }
        )
        
        print(f"[OK] Created ECHS plan covering {len(formulary)} drugs")
        return echs
    
    def create_all_plans(self) -> Tuple[InsurancePlan, InsurancePlan, InsurancePlan]:
        """
        Create all government insurance plans based on NLEM.
        
        Returns:
            Tuple of (CGHS, PM-JAY, ECHS) insurance plans
        """
        print("\n" + "="*70)
        print("Creating Government Insurance Plans from NLEM")
        print("="*70 + "\n")
        
        cghs = self.create_cghs_plan()
        pmjay = self.create_pmjay_plan()
        echs = self.create_echs_plan()
        
        return cghs, pmjay, echs
    
    def check_drug_coverage(
        self,
        inn_name: str,
        plans: Tuple[InsurancePlan, InsurancePlan, InsurancePlan]
    ) -> Dict[str, bool]:
        """
        Check if a drug is covered by government schemes.
        
        Args:
            inn_name: INN name of drug to check
            plans: Tuple of (CGHS, PM-JAY, ECHS) plans
            
        Returns:
            Dictionary with coverage status for each plan
        """
        cghs, pmjay, echs = plans
        
        return {
            "CGHS": inn_name in cghs.formulary_list,
            "PM-JAY": inn_name in pmjay.formulary_list,
            "ECHS": inn_name in echs.formulary_list,
            "essential_medicine": any(
                drug["inn_name"] == inn_name for drug in self.nlem_drugs
            )
        }
    
    def get_coverage_summary(
        self,
        plans: Tuple[InsurancePlan, InsurancePlan, InsurancePlan]
    ) -> Dict:
        """
        Get summary of coverage across all plans.
        
        Returns:
            Dictionary with coverage statistics
        """
        cghs, pmjay, echs = plans
        
        # Count drugs by category
        category_coverage = {}
        categories = self.parser.get_categories(self.nlem_drugs)
        
        for category in categories:
            drugs_in_cat = self.parser.get_by_category(self.nlem_drugs, category)
            category_coverage[category] = len(drugs_in_cat)
        
        return {
            "total_essential_drugs": len(self.nlem_drugs),
            "cghs_coverage": len(cghs.formulary_list),
            "pmjay_coverage": len(pmjay.formulary_list),
            "echs_coverage": len(echs.formulary_list),
            "categories": len(categories),
            "category_breakdown": category_coverage,
            "nlem_version": self.nlem_version
        }
    
    def export_coverage_report(
        self,
        plans: Tuple[InsurancePlan, InsurancePlan, InsurancePlan],
        output_path: str = None
    ):
        """
        Export detailed coverage report.
        
        Args:
            plans: Tuple of insurance plans
            output_path: Optional path to save report
        """
        cghs, pmjay, echs = plans
        summary = self.get_coverage_summary(plans)
        
        cghs_annual_limit = cghs.metadata.get('annual_limit_inr')
        cghs_annual_limit_str = "Unlimited" if cghs_annual_limit is None else f"₹{cghs_annual_limit:,}"
        
        pmjay_annual_limit = pmjay.metadata.get('annual_limit_inr')
        
        echs_annual_limit = echs.metadata.get('annual_limit_inr')
        echs_annual_limit_str = "Unlimited" if echs_annual_limit is None else f"₹{echs_annual_limit:,}"
        
        report = f"""
================================================================
         GOVERNMENT INSURANCE COVERAGE REPORT
              Based on NLEM {summary['nlem_version']}
================================================================

>> Overall Coverage:
   • Total Essential Drugs: {summary['total_essential_drugs']}
   • CGHS Coverage: {summary['cghs_coverage']} drugs (100%)
   • PM-JAY Coverage: {summary['pmjay_coverage']} drugs (100%)
   • ECHS Coverage: {summary['echs_coverage']} drugs (100%)
   • Drug Categories: {summary['categories']}

>> Insurance Plan Details:

1. CGHS (Central Government Health Scheme)
   • Plan ID: {cghs.plan_id}
   • Beneficiaries: {cghs.metadata.get('eligibility_criteria')}
   • Coverage Tier: {cghs.coverage_tier}
   • Copay: {cghs.metadata.get('copay_percentage')}%
   • Annual Limit: {cghs_annual_limit_str}
   • Prior Auth Required: {cghs.metadata.get('prior_auth_required')}
   • Website: {cghs.metadata.get('website')}

2. PM-JAY (Pradhan Mantri Jan Arogya Yojana)
   • Plan ID: {pmjay.plan_id}
   • Beneficiaries: {pmjay.metadata.get('eligibility_criteria')}
   • Coverage Tier: {pmjay.coverage_tier}
   • Copay: {pmjay.metadata.get('copay_percentage')}%
   • Annual Limit: Rs.{pmjay_annual_limit:,} per family
   • Prior Auth Required: {pmjay.metadata.get('prior_auth_required')}
   • Website: {pmjay.metadata.get('website')}

3. ECHS (Ex-Servicemen Health Scheme)
   • Plan ID: {echs.plan_id}
   • Beneficiaries: {echs.metadata.get('eligibility_criteria')}
   • Coverage Tier: {echs.coverage_tier}
   • Copay: {echs.metadata.get('copay_percentage')}%
   • Annual Limit: {echs_annual_limit_str}
   • Prior Auth Required: {echs.metadata.get('prior_auth_required')}
   • Website: {echs.metadata.get('website')}

>> Coverage by Category:
"""
        
        for category, count in sorted(summary['category_breakdown'].items(), key=lambda x: -x[1]):
            report += f"   • {category}: {count} drugs\n"
        
        report += f"""
[OK] All {summary['total_essential_drugs']} essential medicines are covered by government schemes
[OK] No prior authorization required for NLEM drugs
[OK] Zero copay for all three schemes
"""
        
        print(report)
        
        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report)
            print(f"\n📄 Report saved to: {output_path}")


def run_nlem_ingestion(csv_path: str = "data/raw/nlem_2022_sample.csv"):
    """
    Run complete NLEM ingestion pipeline.
    
    Args:
        csv_path: Path to NLEM CSV file
        
    Returns:
        Tuple of (pipeline, plans, nlem_drugs)
    """
    pipeline = NLEMIngestionPipeline(nlem_version="2022")
    
    # Load NLEM data
    nlem_drugs = pipeline.load_nlem_data(csv_path)
    
    # Create insurance plans
    plans = pipeline.create_all_plans()
    
    # Export report
    pipeline.export_coverage_report(plans)
    
    return pipeline, plans, nlem_drugs


if __name__ == "__main__":
    print("="*70)
    print("NLEM → Government Insurance Coverage Ingestion")
    print("="*70 + "\n")
    
    # Run ingestion
    pipeline, (cghs, pmjay, echs), nlem_drugs = run_nlem_ingestion()
    
    # Test coverage checks
    print("\n" + "="*70)
    print("Testing Drug Coverage Checks")
    print("="*70 + "\n")
    
    test_drugs = ["Metformin", "Aspirin", "Amoxicillin", "Random Drug Not In NLEM"]
    
    for drug in test_drugs:
        coverage = pipeline.check_drug_coverage(drug, (cghs, pmjay, echs))
        print(f"Drug: {drug}")
        print(f"   CGHS: {'Yes' if coverage['CGHS'] else 'No'}")
        print(f"   PM-JAY: {'Yes' if coverage['PM-JAY'] else 'No'}")
        print(f"   ECHS: {'Yes' if coverage['ECHS'] else 'No'}")
        print(f"   Essential Medicine: {'Yes' if coverage['essential_medicine'] else 'No'}")
        print()
