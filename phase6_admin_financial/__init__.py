"""
Phase 6: Administrative/Financial Module
=========================================

This module provides ingestion and query capabilities for administrative
and financial data related to drugs:

- Billing codes (HCPCS, ATC, ICD-10)
- Insurance coverage (CGHS, PM-JAY, ECHS, private plans)
- Prior authorization requirements

Usage:
    # Quick single drug ingestion
    from phase6_admin_financial import ingest_drug_admin_data
    result = ingest_drug_admin_data("198440", "epinephrine")
    
    # Full control with service
    from phase6_admin_financial import AdminFinancialIngestionService
    service = AdminFinancialIngestionService()
    result = service.ingest_drug_admin_data("198440", "epinephrine")
    
    # Individual clients
    from phase6_admin_financial import BillingCodeClient, InsurancePlanClient
    billing_client = BillingCodeClient()
    insurance_client = InsurancePlanClient()
"""

# Core ingestion service
from .admin_financial_ingestion_service import (
    AdminFinancialIngestionService,
    AdminFinancialIngestionResult,
    ingest_drug_admin_data,
    ingest_batch_admin_data
)

# Individual clients
from .billing_code_client import BillingCodeClient
from .insurance_plan_client import InsurancePlanClient
from .prior_auth_client import PriorAuthorizationClient

# Data quality utilities
from .data_quality import (
    validate_billing_code,
    validate_insurance_plan,
    validate_prior_authorization,
    validate_batch,
    deduplicate_billing_codes,
    deduplicate_insurance_plans,
    deduplicate_prior_authorizations,
    detect_billing_code_conflicts,
    detect_coverage_conflicts
)

__all__ = [
    # Main service
    'AdminFinancialIngestionService',
    'AdminFinancialIngestionResult',
    'ingest_drug_admin_data',
    'ingest_batch_admin_data',
    
    # Clients
    'BillingCodeClient',
    'InsurancePlanClient',
    'PriorAuthorizationClient',
    
    # Data quality
    'validate_billing_code',
    'validate_insurance_plan',
    'validate_prior_authorization',
    'validate_batch',
    'deduplicate_billing_codes',
    'deduplicate_insurance_plans',
    'deduplicate_prior_authorizations',
    'detect_billing_code_conflicts',
    'detect_coverage_conflicts',
]

__version__ = '1.0.0'
__author__ = 'MediThon26 Team'
