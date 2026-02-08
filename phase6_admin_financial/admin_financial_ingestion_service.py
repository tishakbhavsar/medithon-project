"""
Phase 6 — Administrative/Financial Ingestion Service
====================================================

Orchestrates ingestion of administrative and financial data for drugs:
1. Billing Codes (HCPCS, ICD-10, ATC)
2. Insurance Coverage (CGHS, PM-JAY, ECHS)
3. Prior Authorization Requirements

This service coordinates all Phase 6 data sources and creates the
appropriate ontology entities with proper provenance tracking.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ontology.entities import DrugMolecule, BillingCode, InsurancePlan, PriorAuthorization
from phase6_admin_financial.billing_code_client import BillingCodeClient
from phase6_admin_financial.insurance_plan_client import InsurancePlanClient
from phase6_admin_financial.prior_auth_client import PriorAuthorizationClient


@dataclass
class AdminFinancialIngestionResult:
    """
    Result of admin/financial ingestion for one DrugMolecule.
    
    Contains:
    - Billing codes found
    - Insurance plans covering the drug
    - Prior authorization requirements
    - Success/failure status
    - Source metadata
    """
    drug_rxcui: str
    drug_inn: str
    
    # Entities created
    billing_codes: List[BillingCode] = field(default_factory=list)
    insurance_plans: List[InsurancePlan] = field(default_factory=list)
    prior_authorizations: List[PriorAuthorization] = field(default_factory=list)
    
    # Source tracking
    billing_attempted: bool = False
    billing_success: bool = False
    insurance_attempted: bool = False
    insurance_success: bool = False
    prior_auth_attempted: bool = False
    prior_auth_success: bool = False
    
    # Error/warning tracking
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    def has_billing_codes(self) -> bool:
        """Check if any billing codes were found."""
        return len(self.billing_codes) > 0
    
    def has_insurance_coverage(self) -> bool:
        """Check if any insurance plans cover this drug."""
        return len(self.insurance_plans) > 0
    
    def requires_prior_authorization(self) -> bool:
        """Check if any prior authorization is required."""
        return any(pa.required for pa in self.prior_authorizations)
    
    def get_source_summary(self) -> str:
        """Get human-readable source summary."""
        sources = []
        if self.billing_success:
            sources.append(f"Billing ({len(self.billing_codes)} codes)")
        if self.insurance_success:
            sources.append(f"Insurance ({len(self.insurance_plans)} plans)")
        if self.prior_auth_success:
            sources.append(f"Prior Auth ({len(self.prior_authorizations)} requirements)")
        
        if sources:
            return ", ".join(sources)
        return "No data found"
    
    def get_summary(self) -> Dict[str, Any]:
        """Get comprehensive summary statistics."""
        return {
            "drug_rxcui": self.drug_rxcui,
            "drug_inn": self.drug_inn,
            "billing_codes_count": len(self.billing_codes),
            "insurance_plans_count": len(self.insurance_plans),
            "prior_auth_count": len(self.prior_authorizations),
            "requires_pa": self.requires_prior_authorization(),
            "sources": self.get_source_summary(),
            "errors": len(self.errors),
            "warnings": len(self.warnings)
        }
    
    def get_government_coverage(self) -> List[InsurancePlan]:
        """Get only government insurance schemes."""
        return [plan for plan in self.insurance_plans if plan.is_government_scheme()]
    
    def get_private_coverage(self) -> List[InsurancePlan]:
        """Get only private insurance plans."""
        return [plan for plan in self.insurance_plans if not plan.is_government_scheme()]


class AdminFinancialIngestionService:
    """
    Orchestrates administrative and financial data ingestion.
    
    This service:
    - Calls billing code clients to get HCPCS/ICD-10/ATC codes
    - Queries insurance plan databases for coverage
    - Retrieves prior authorization requirements
    - Creates appropriate ontology entities
    - Tracks provenance and data quality
    
    Usage:
        service = AdminFinancialIngestionService()
        result = service.ingest_drug_admin_data(
            drug_rxcui="198440",
            drug_inn="epinephrine"
        )
        
        print(f"Found {len(result.billing_codes)} billing codes")
        print(f"Covered by {len(result.insurance_plans)} plans")
        if result.requires_prior_authorization():
            print("Prior authorization required")
    """
    
    def __init__(
        self,
        billing_client: Optional[BillingCodeClient] = None,
        insurance_client: Optional[InsurancePlanClient] = None,
        prior_auth_client: Optional[PriorAuthorizationClient] = None
    ):
        """
        Initialize service with optional custom clients.
        
        Args:
            billing_client: Client for billing code queries
            insurance_client: Client for insurance plan queries
            prior_auth_client: Client for prior authorization queries
        """
        self.billing_client = billing_client or BillingCodeClient()
        self.insurance_client = insurance_client or InsurancePlanClient()
        self.prior_auth_client = prior_auth_client or PriorAuthorizationClient()
    
    def ingest_drug_admin_data(
        self,
        drug_rxcui: str,
        drug_inn: str,
        include_billing: bool = True,
        include_insurance: bool = True,
        include_prior_auth: bool = True
    ) -> AdminFinancialIngestionResult:
        """
        Ingest all administrative and financial data for a drug.
        
        Args:
            drug_rxcui: RxNorm RxCUI for the drug
            drug_inn: International Nonproprietary Name
            include_billing: Whether to fetch billing codes
            include_insurance: Whether to fetch insurance coverage
            include_prior_auth: Whether to fetch prior auth requirements
        
        Returns:
            AdminFinancialIngestionResult with all data found
        """
        result = AdminFinancialIngestionResult(
            drug_rxcui=drug_rxcui,
            drug_inn=drug_inn
        )
        
        # Step 1: Ingest billing codes
        if include_billing:
            self._ingest_billing_codes(drug_rxcui, result)
        
        # Step 2: Ingest insurance coverage
        if include_insurance:
            self._ingest_insurance_coverage(drug_rxcui, result)
        
        # Step 3: Ingest prior authorization requirements
        if include_prior_auth:
            self._ingest_prior_authorization(drug_rxcui, result)
        
        return result
    
    def _ingest_billing_codes(
        self,
        drug_rxcui: str,
        result: AdminFinancialIngestionResult
    ) -> None:
        """
        Ingest billing codes for a drug.
        
        Sources:
        - HCPCS codes (Healthcare Common Procedure Coding System)
        - ICD-10 codes
        - ATC codes (Anatomical Therapeutic Chemical)
        """
        result.billing_attempted = True
        
        try:
            # Get primary billing code
            billing_code = self.billing_client.get_billing_code_for_drug(drug_rxcui)
            if billing_code:
                result.billing_codes.append(billing_code)
            
            # Get all associated codes (might have multiple)
            all_codes = self.billing_client.get_all_codes_for_drug(drug_rxcui)
            for code in all_codes:
                if code not in result.billing_codes:
                    result.billing_codes.append(code)
            
            if result.billing_codes:
                result.billing_success = True
            else:
                result.warnings.append("No billing codes found")
        
        except Exception as e:
            result.errors.append(f"Billing code ingestion failed: {str(e)}")
    
    def _ingest_insurance_coverage(
        self,
        drug_rxcui: str,
        result: AdminFinancialIngestionResult
    ) -> None:
        """
        Ingest insurance coverage information for a drug.
        
        Sources:
        - CGHS (Central Government Health Scheme)
        - PM-JAY (Ayushman Bharat)
        - ECHS (Ex-Servicemen Contributory Health Scheme)
        - State government schemes
        - Private insurance formularies
        """
        result.insurance_attempted = True
        
        try:
            # Get coverage information from all plans
            covering_plans = self.insurance_client.get_plans_covering_drug(drug_rxcui)
            
            if covering_plans:
                result.insurance_plans.extend(covering_plans)
                result.insurance_success = True
            else:
                result.warnings.append("No insurance coverage found")
        
        except Exception as e:
            result.errors.append(f"Insurance coverage ingestion failed: {str(e)}")
    
    def _ingest_prior_authorization(
        self,
        drug_rxcui: str,
        result: AdminFinancialIngestionResult
    ) -> None:
        """
        Ingest prior authorization requirements for a drug.
        
        Checks all insurance plans to see if PA is required and
        retrieves the specific requirements and criteria.
        """
        result.prior_auth_attempted = True
        
        try:
            # Get PA requirements for each insurance plan
            for plan in result.insurance_plans:
                pa_required = self.prior_auth_client.check_prior_auth_required(
                    drug_rxcui,
                    plan.plan_id
                )
                
                if pa_required:
                    pa_details = self.prior_auth_client.get_prior_auth_details(
                        drug_rxcui,
                        plan.plan_id
                    )
                    if pa_details:
                        result.prior_authorizations.append(pa_details)
            
            if result.prior_authorizations or result.insurance_plans:
                result.prior_auth_success = True
            else:
                result.warnings.append("No prior authorization data found")
        
        except Exception as e:
            result.errors.append(f"Prior authorization ingestion failed: {str(e)}")
    
    def ingest_batch(
        self,
        drugs: List[Dict[str, str]],
        include_billing: bool = True,
        include_insurance: bool = True,
        include_prior_auth: bool = True
    ) -> List[AdminFinancialIngestionResult]:
        """
        Ingest administrative data for multiple drugs in batch.
        
        Args:
            drugs: List of dicts with 'rxcui' and 'inn' keys
            include_billing: Whether to fetch billing codes
            include_insurance: Whether to fetch insurance coverage
            include_prior_auth: Whether to fetch prior auth requirements
        
        Returns:
            List of AdminFinancialIngestionResult objects
        """
        results = []
        
        for drug in drugs:
            result = self.ingest_drug_admin_data(
                drug_rxcui=drug['rxcui'],
                drug_inn=drug['inn'],
                include_billing=include_billing,
                include_insurance=include_insurance,
                include_prior_auth=include_prior_auth
            )
            results.append(result)
        
        return results
    
    def get_batch_summary(
        self,
        results: List[AdminFinancialIngestionResult]
    ) -> Dict[str, Any]:
        """
        Get summary statistics for a batch ingestion.
        
        Args:
            results: List of ingestion results
        
        Returns:
            Dictionary with summary statistics
        """
        total_drugs = len(results)
        total_billing_codes = sum(len(r.billing_codes) for r in results)
        total_insurance_plans = sum(len(r.insurance_plans) for r in results)
        total_pa_requirements = sum(len(r.prior_authorizations) for r in results)
        
        drugs_with_billing = sum(1 for r in results if r.has_billing_codes())
        drugs_with_insurance = sum(1 for r in results if r.has_insurance_coverage())
        drugs_requiring_pa = sum(1 for r in results if r.requires_prior_authorization())
        
        total_errors = sum(len(r.errors) for r in results)
        total_warnings = sum(len(r.warnings) for r in results)
        
        return {
            "total_drugs": total_drugs,
            "total_billing_codes": total_billing_codes,
            "total_insurance_plans": total_insurance_plans,
            "total_pa_requirements": total_pa_requirements,
            "drugs_with_billing": drugs_with_billing,
            "drugs_with_insurance": drugs_with_insurance,
            "drugs_requiring_pa": drugs_requiring_pa,
            "total_errors": total_errors,
            "total_warnings": total_warnings,
            "success_rate": {
                "billing": f"{drugs_with_billing}/{total_drugs}",
                "insurance": f"{drugs_with_insurance}/{total_drugs}",
                "prior_auth": f"{drugs_requiring_pa}/{total_drugs}"
            }
        }


# Convenience functions for common operations

def ingest_drug_admin_data(drug_rxcui: str, drug_inn: str) -> AdminFinancialIngestionResult:
    """
    Quick function to ingest all admin/financial data for a single drug.
    
    Args:
        drug_rxcui: RxNorm RxCUI
        drug_inn: International Nonproprietary Name
    
    Returns:
        AdminFinancialIngestionResult
    """
    service = AdminFinancialIngestionService()
    return service.ingest_drug_admin_data(drug_rxcui, drug_inn)


def ingest_batch_admin_data(drugs: List[Dict[str, str]]) -> List[AdminFinancialIngestionResult]:
    """
    Quick function to ingest admin/financial data for multiple drugs.
    
    Args:
        drugs: List of dicts with 'rxcui' and 'inn' keys
    
    Returns:
        List of AdminFinancialIngestionResult objects
    """
    service = AdminFinancialIngestionService()
    return service.ingest_batch(drugs)
