"""
Unified Reimbursement Query Service

Single interface to check drug coverage, pricing, and reimbursement
across ALL available sources:
- Government schemes (CGHS, PM-JAY, ECHS, ESI)
- Private insurance (Star Health, ICICI, HDFC, etc.)
- Pricing data (Jan Aushadhi, NPPA ceiling)
- Reimbursement codes

Provides clinical decision support by showing:
- Which insurance plans cover a drug
- Comparative pricing across sources
- Patient out-of-pocket costs
- Best reimbursement options
"""

import sys
import os
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from ontology.entities import InsurancePlan, BillingCode


@dataclass
class DrugCoverageResult:
    """Result of checking drug coverage across all sources"""
    drug_name: str
    
    # Insurance coverage
    government_coverage: Dict[str, bool]  # scheme_name -> covered
    private_coverage: Dict[str, bool]     # insurer -> covered
    
    # Pricing
    mrp_price: Optional[float]
    jan_aushadhi_price: Optional[float]
    nppa_ceiling_price: Optional[float]
    
    # Reimbursement
    billing_codes: List[str]
    
    # Best options
    best_copay_plan: Optional[str]
    best_price_source: Optional[str]
    estimated_out_of_pocket: Optional[float]


class UnifiedReimbursementService:
    """
    Unified service to query all reimbursement sources
    
    Usage:
        service = UnifiedReimbursementService()
        service.load_all_plans()
        result = service.check_drug_coverage('Metformin', patient_insurance='CGHS')
    """
    
    def __init__(self):
        self.government_plans: Dict[str, InsurancePlan] = {}
        self.private_plans: Dict[str, InsurancePlan] = {}
        self.billing_codes: Dict[str, List[BillingCode]] = {}  # drug_name -> codes
        self.nppa_prices: Dict[str, float] = {}  # drug_name -> ceiling_price
        self.jan_aushadhi_prices: Dict[str, float] = {}  # drug_name -> price
        self.mrp_prices: Dict[str, float] = {}  # drug_name -> market_price
    
    def load_government_schemes(self):
        """Load all government insurance schemes"""
        from phase6_admin_financial.pipelines.nlem_ingestion import run_nlem_ingestion
        from phase6_admin_financial.pipelines.esi_ingestion import run_esi_ingestion
        
        print("[INFO] Loading government insurance schemes...")
        
        # Load NLEM-based schemes (CGHS, PM-JAY, ECHS)
        _, (cghs, pmjay, echs), _ = run_nlem_ingestion()
        self.government_plans['CGHS'] = cghs
        self.government_plans['PM-JAY'] = pmjay
        self.government_plans['ECHS'] = echs
        
        # Load ESI
        _, esi = run_esi_ingestion()
        self.government_plans['ESI'] = esi
        
        print(f"[OK] Loaded {len(self.government_plans)} government schemes")
    
    def load_private_insurance(self):
        """Load private insurance plans"""
        from phase6_admin_financial.pipelines.private_insurance_ingestion import run_private_insurance_ingestion
        
        print("[INFO] Loading private insurance plans...")
        
        plans, _ = run_private_insurance_ingestion()
        
        for plan in plans:
            insurer = plan.metadata.get('insurer', plan.plan_id)
            self.private_plans[insurer] = plan
        
        print(f"[OK] Loaded {len(self.private_plans)} private insurance plans")
    
    def load_pricing_data(self):
        """Load pricing data from all sources"""
        from phase6_admin_financial.pipelines.reimbursement_ingestion import run_reimbursement_ingestion
        
        print("[INFO] Loading pricing data...")
        
        # Load Jan Aushadhi + MRP prices
        pipeline, codes, products = run_reimbursement_ingestion()
        
        # Extract pricing from billing codes
        for code in codes:
            drug_name = code.metadata.get('generic_name', '').title()
            price = code.reimbursement_amount_inr
            
            if 'MRP' in code.code:
                self.mrp_prices[drug_name] = price
            elif 'PMBJP' in code.code:
                self.jan_aushadhi_prices[drug_name] = price
        
        # Load NPPA ceiling prices (optional - requires bs4)
        try:
            from phase6_admin_financial.scrapers.nppa_scraper import scrape_nppa_to_file
            nppa_data = scrape_nppa_to_file()
            for item in nppa_data:
                drug_name = item['drug_name']
                self.nppa_prices[drug_name] = item['ceiling_price_inr']
        except ImportError:
            print("[WARN] NPPA scraper requires 'bs4' package - skipping NPPA prices")
        except Exception as e:
            print(f"[WARN] Could not load NPPA prices: {e}")
        
        print(f"[OK] Loaded pricing for {len(self.mrp_prices)} drugs")
    
    def load_all_plans(self):
        """Load all insurance plans and pricing data"""
        print("\n" + "=" * 60)
        print("Loading Unified Reimbursement Data")
        print("=" * 60)
        print()
        
        self.load_government_schemes()
        self.load_private_insurance()
        self.load_pricing_data()
        
        print("\n[OK] All reimbursement data loaded!")
    
    def check_drug_coverage(
        self, 
        drug_name: str,
        patient_insurance: Optional[str] = None
    ) -> DrugCoverageResult:
        """
        Check drug coverage across all sources
        
        Args:
            drug_name: INN name of drug
            patient_insurance: Patient's current insurance (optional)
            
        Returns:
            DrugCoverageResult with comprehensive coverage info
        """
        drug_name_lower = drug_name.lower()
        
        # Check government coverage
        gov_coverage = {}
        for scheme_name, plan in self.government_plans.items():
            covered = any(drug_name_lower in drug.lower() for drug in plan.formulary_list)
            gov_coverage[scheme_name] = covered
        
        # Check private coverage
        private_coverage = {}
        for insurer, plan in self.private_plans.items():
            covered = any(drug_name_lower in drug.lower() for drug in plan.formulary_list)
            private_coverage[insurer] = covered
        
        # Get pricing
        mrp = self.mrp_prices.get(drug_name)
        jan_aushadhi = self.jan_aushadhi_prices.get(drug_name)
        nppa_ceiling = self.nppa_prices.get(drug_name)
        
        # Find best options
        best_copay_plan = None
        min_copay = 100.0
        
        # Check government plans first (usually 0% copay)
        for scheme_name, plan in self.government_plans.items():
            if gov_coverage.get(scheme_name):
                copay = plan.metadata.get('copay_percentage', 0)
                if copay < min_copay:
                    min_copay = copay
                    best_copay_plan = scheme_name
        
        # Check private plans
        for insurer, plan in self.private_plans.items():
            if private_coverage.get(insurer):
                copay = plan.metadata.get('copay_percentage', 0)
                if copay < min_copay:
                    min_copay = copay
                    best_copay_plan = insurer
        
        # Best price source
        prices = {
            'Jan Aushadhi': jan_aushadhi,
            'NPPA Ceiling': nppa_ceiling,
            'Market (MRP)': mrp,
        }
        best_price_source = min(
            ((k, v) for k, v in prices.items() if v is not None),
            key=lambda x: x[1],
            default=(None, None)
        )[0]
        
        # Estimate out-of-pocket cost
        out_of_pocket = None
        if patient_insurance:
            # Get patient's plan
            patient_plan = (self.government_plans.get(patient_insurance) or 
                           self.private_plans.get(patient_insurance))
            
            if patient_plan and jan_aushadhi:
                copay_pct = patient_plan.metadata.get('copay_percentage', 0)
                out_of_pocket = jan_aushadhi * (copay_pct / 100)
        
        return DrugCoverageResult(
            drug_name=drug_name,
            government_coverage=gov_coverage,
            private_coverage=private_coverage,
            mrp_price=mrp,
            jan_aushadhi_price=jan_aushadhi,
            nppa_ceiling_price=nppa_ceiling,
            billing_codes=[],  # TODO: link billing codes
            best_copay_plan=best_copay_plan,
            best_price_source=best_price_source,
            estimated_out_of_pocket=out_of_pocket,
        )
    
    def compare_insurance_plans(
        self, 
        drug_list: List[str]
    ) -> Dict[str, Dict[str, any]]:
        """
        Compare insurance plans based on coverage of drug list
        
        Args:
            drug_list: List of drugs patient needs
            
        Returns:
            Comparison of plans with coverage rates
        """
        comparisons = {}
        
        # Government plans
        for scheme_name, plan in self.government_plans.items():
            covered = sum(
                1 for drug in drug_list
                if any(drug.lower() in d.lower() for d in plan.formulary_list)
            )
            
            comparisons[scheme_name] = {
                'type': 'government',
                'coverage_count': covered,
                'coverage_percentage': (covered / len(drug_list)) * 100,
                'copay': plan.metadata.get('copay_percentage', 0),
                'annual_limit': plan.metadata.get('annual_limit_inr'),
                'premium': 0,  # Government schemes are free/employer-paid
            }
        
        # Private plans
        for insurer, plan in self.private_plans.items():
            covered = sum(
                1 for drug in drug_list
                if any(drug.lower() in d.lower() for d in plan.formulary_list)
            )
            
            comparisons[insurer] = {
                'type': 'private',
                'coverage_count': covered,
                'coverage_percentage': (covered / len(drug_list)) * 100,
                'copay': plan.metadata.get('copay_percentage', 0),
                'annual_limit': plan.metadata.get('annual_limit_inr'),
                'premium': plan.metadata.get('premium_estimate_inr_yearly', 0),
            }
        
        return comparisons
    
    def get_summary_statistics(self) -> Dict[str, any]:
        """Get summary statistics of loaded data"""
        return {
            'government_schemes': len(self.government_plans),
            'private_insurers': len(self.private_plans),
            'total_plans': len(self.government_plans) + len(self.private_plans),
            'drugs_with_mrp': len(self.mrp_prices),
            'drugs_with_jan_aushadhi': len(self.jan_aushadhi_prices),
            'drugs_with_nppa_ceiling': len(self.nppa_prices),
        }


if __name__ == "__main__":
    # Demo
    print("=" * 60)
    print("UNIFIED REIMBURSEMENT SERVICE DEMO")
    print("=" * 60)
    
    service = UnifiedReimbursementService()
    service.load_all_plans()
    
    # Check drug coverage
    print("\n" + "=" * 60)
    print("Drug Coverage Check: Metformin")
    print("=" * 60)
    
    result = service.check_drug_coverage('Metformin', patient_insurance='CGHS')
    
    print(f"\n>> Government Coverage:")
    for scheme, covered in result.government_coverage.items():
        print(f"   {scheme}: {'Yes' if covered else 'No'}")
    
    print(f"\n>> Private Insurance Coverage:")
    for insurer, covered in list(result.private_coverage.items())[:3]:
        print(f"   {insurer}: {'Yes' if covered else 'No'}")
    
    print(f"\n>> Pricing:")
    if result.mrp_price:
        print(f"   Market Price (MRP): Rs.{result.mrp_price}")
    if result.jan_aushadhi_price:
        print(f"   Jan Aushadhi: Rs.{result.jan_aushadhi_price}")
    if result.nppa_ceiling_price:
        print(f"   NPPA Ceiling: Rs.{result.nppa_ceiling_price}")
    
    print(f"\n>> Recommendations:")
    print(f"   Best Coverage: {result.best_copay_plan}")
    print(f"   Best Price: {result.best_price_source}")
    if result.estimated_out_of_pocket is not None:
        print(f"   Out-of-Pocket (CGHS): Rs.{result.estimated_out_of_pocket}")
    
    # Compare plans
    print("\n" + "=" * 60)
    print("Insurance Plan Comparison")
    print("=" * 60)
    
    test_drugs = ['Metformin', 'Atorvastatin', 'Amlodipine']
    comparisons = service.compare_insurance_plans(test_drugs)
    
    print(f"\n{'Plan':<30} {'Type':<12} {'Coverage':<10} {'Copay':<8} {'Premium/Year'}")
    print("-" * 80)
    
    for plan_name, data in list(comparisons.items())[:6]:
        coverage = f"{data['coverage_count']}/{len(test_drugs)}"
        copay = f"{data['copay']}%"
        premium = f"Rs.{data['premium']:,}" if data['premium'] > 0 else "Free"
        
        print(f"{plan_name:<30} {data['type']:<12} {coverage:<10} {copay:<8} {premium}")
    
    print("\n[OK] Unified reimbursement service demo complete!")
