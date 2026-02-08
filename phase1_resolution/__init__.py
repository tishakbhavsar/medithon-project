"""
Phase 1 — Brand Resolution Module
==================================

Identity & Brand Normalization for India + global markets.

Implements the 5-step resolution algorithm:
1. Parse brand string
2. India brand lookup
3. INN validation
4. RxNorm resolution  
5. Graph creation

Exit criteria for Phase 1:
- Every brand → exactly one DrugMolecule
- Every brand → exactly one SaltForm (or multiple for FDC)
- Every DrugMolecule has RxCUI + INN
"""

from .brand_resolver import BrandResolver, ResolutionResult, BrandParseResult, get_resolver
from .rxnorm_client import RxNormClient, RxNormResult, get_rxnorm_client
from .inn_validator import INNValidator, INNInfo, get_inn_validator

__all__ = [
    # Core resolver
    "BrandResolver",
    "ResolutionResult",
    "BrandParseResult",
    "get_resolver",
    
    # RxNorm client
    "RxNormClient",
    "RxNormResult",
    "get_rxnorm_client",
    
    # INN validator
    "INNValidator",
    "INNInfo",
    "get_inn_validator",
]
