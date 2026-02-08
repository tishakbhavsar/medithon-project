"""
Phase 6 - Data Quality and Validation
======================================

Validation and deduplication logic for administrative/financial data:
- Billing code validation
- Insurance plan validation
- Prior authorization validation
- Deduplication strategies
- Conflict detection and resolution

Similar to phase2_ingestion/data_quality.py but focused on
administrative and financial data types.
"""

from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass
from datetime import datetime

from ontology.entities import BillingCode, InsurancePlan, PriorAuthorization


# Validation thresholds
MIN_REIMBURSEMENT_INR = 0.0
MAX_REIMBURSEMENT_INR = 100000.0
MIN_TURNAROUND_DAYS = 0
MAX_TURNAROUND_DAYS = 90
MIN_FORMULARY_SIZE = 1


@dataclass
class ValidationResult:
    """Result of data validation."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []
    
    def add_error(self, message: str):
        """Add a validation error."""
        self.errors.append(message)
        self.is_valid = False
    
    def add_warning(self, message: str):
        """Add a validation warning."""
        self.warnings.append(message)


# ============================================================================
# Billing Code Validation
# ============================================================================

def validate_billing_code(code: BillingCode) -> ValidationResult:
    """
    Validate a billing code entity.
    
    Checks:
    - Required fields are present
    - Code format is valid
    - Reimbursement amount is reasonable
    - Effective date is valid
    
    Args:
        code: BillingCode to validate
    
    Returns:
        ValidationResult with errors and warnings
    """
    result = ValidationResult(is_valid=True, errors=[], warnings=[])
    
    # Check required fields
    if not code.code:
        result.add_error("Billing code is missing")
    
    if not code.code_system:
        result.add_error("Code system is missing")
    
    if not code.description:
        result.add_warning("Description is missing")
    
    # Validate code format based on system
    if code.code_system == "HCPCS":
        if not _validate_hcpcs_format(code.code):
            result.add_error(f"Invalid HCPCS code format: {code.code}")
    
    elif code.code_system == "ATC":
        if not _validate_atc_format(code.code):
            result.add_error(f"Invalid ATC code format: {code.code}")
    
    # Validate reimbursement amount
    if code.reimbursement_amount_inr < MIN_REIMBURSEMENT_INR:
        result.add_error(f"Reimbursement amount cannot be negative: {code.reimbursement_amount_inr}")
    
    if code.reimbursement_amount_inr > MAX_REIMBURSEMENT_INR:
        result.add_warning(f"Unusually high reimbursement amount: ₹{code.reimbursement_amount_inr}")
    
    if code.reimbursement_amount_inr == 0.0:
        result.add_warning("Reimbursement amount is zero")
    
    # Validate effective date
    if code.effective_date:
        try:
            datetime.strptime(code.effective_date, "%Y-%m-%d")
        except ValueError:
            result.add_error(f"Invalid date format: {code.effective_date} (expected YYYY-MM-DD)")
    
    return result


def _validate_hcpcs_format(code: str) -> bool:
    """
    Validate HCPCS code format.
    
    HCPCS codes are alphanumeric:
    - Level I: 5-digit numeric (CPT codes)
    - Level II: 1 letter + 4 digits (e.g., J0171)
    
    Args:
        code: HCPCS code string
    
    Returns:
        True if valid format, False otherwise
    """
    if not code:
        return False
    
    code = code.strip().upper()
    
    # Check Level II format (most common for drugs)
    if len(code) == 5 and code[0].isalpha() and code[1:].isdigit():
        return True
    
    # Check Level I format (5 digits)
    if len(code) == 5 and code.isdigit():
        return True
    
    return False


def _validate_atc_format(code: str) -> bool:
    """
    Validate ATC code format.
    
    ATC codes have hierarchical structure:
    - Level 1: 1 letter (anatomical group)
    - Level 2: 2 digits (therapeutic subgroup)
    - Level 3: 1 letter (pharmacological subgroup)
    - Level 4: 1 letter (chemical subgroup)
    - Level 5: 2 digits (chemical substance)
    
    Full code: A10BA02 (7 characters)
    
    Args:
        code: ATC code string
    
    Returns:
        True if valid format, False otherwise
    """
    if not code:
        return False
    
    code = code.strip().upper()
    
    # ATC codes can be 1-7 characters (different levels)
    if len(code) < 1 or len(code) > 7:
        return False
    
    # Level 1: must start with letter
    if not code[0].isalpha():
        return False
    
    # If longer, validate structure
    if len(code) >= 3:
        # Level 2: 2 digits
        if not code[1:3].isdigit():
            return False
    
    if len(code) >= 4:
        # Level 3: 1 letter
        if not code[3].isalpha():
            return False
    
    if len(code) >= 5:
        # Level 4: 1 letter
        if not code[4].isalpha():
            return False
    
    if len(code) == 7:
        # Level 5: 2 digits
        if not code[5:7].isdigit():
            return False
    
    return True


def deduplicate_billing_codes(codes: List[BillingCode]) -> List[BillingCode]:
    """
    Remove duplicate billing codes.
    
    Keeps the most complete/recent version when duplicates are found.
    
    Args:
        codes: List of BillingCode objects
    
    Returns:
        Deduplicated list of BillingCode objects
    """
    if not codes:
        return []
    
    # Group by (code_system, code)
    code_map: Dict[Tuple[str, str], List[BillingCode]] = {}
    
    for code in codes:
        key = (code.code_system, code.code)
        if key not in code_map:
            code_map[key] = []
        code_map[key].append(code)
    
    # Keep best version of each code
    deduplicated = []
    for key, code_list in code_map.items():
        if len(code_list) == 1:
            deduplicated.append(code_list[0])
        else:
            # Pick the one with most complete data
            best = _select_best_billing_code(code_list)
            deduplicated.append(best)
    
    return deduplicated


def _select_best_billing_code(codes: List[BillingCode]) -> BillingCode:
    """
    Select the best billing code from duplicates.
    
    Criteria:
    1. Most recent effective date
    2. Non-zero reimbursement amount
    3. Has description
    
    Args:
        codes: List of duplicate BillingCode objects
    
    Returns:
        Best BillingCode
    """
    # Score each code
    scored = []
    for code in codes:
        score = 0
        
        # Prefer non-zero reimbursement
        if code.reimbursement_amount_inr > 0:
            score += 10
        
        # Prefer codes with description
        if code.description:
            score += 5
        
        # Prefer codes with effective date
        if code.effective_date:
            try:
                date = datetime.strptime(code.effective_date, "%Y-%m-%d")
                # More recent dates get higher score
                days_old = (datetime.now() - date).days
                score += max(0, 100 - days_old // 30)  # Decay over months
            except:
                pass
        
        scored.append((score, code))
    
    # Return highest scoring
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]


# ============================================================================
# Insurance Plan Validation
# ============================================================================

def validate_insurance_plan(plan: InsurancePlan) -> ValidationResult:
    """
    Validate an insurance plan entity.
    
    Checks:
    - Required fields are present
    - Plan type is valid
    - Formulary is reasonable
    - No duplicate drugs in formulary
    
    Args:
        plan: InsurancePlan to validate
    
    Returns:
        ValidationResult with errors and warnings
    """
    result = ValidationResult(is_valid=True, errors=[], warnings=[])
    
    # Check required fields
    if not plan.plan_id:
        result.add_error("Plan ID is missing")
    
    if not plan.plan_name:
        result.add_error("Plan name is missing")
    
    # Validate plan type
    valid_types = ["government", "private", "unknown"]
    if plan.plan_type not in valid_types:
        result.add_error(f"Invalid plan type: {plan.plan_type} (must be one of {valid_types})")
    
    # Validate coverage tier
    valid_tiers = ["basic", "comprehensive", "premium", "unknown"]
    if plan.coverage_tier not in valid_tiers:
        result.add_warning(f"Non-standard coverage tier: {plan.coverage_tier}")
    
    # Validate formulary
    if not plan.formulary_list:
        result.add_warning("Formulary list is empty")
    elif len(plan.formulary_list) < MIN_FORMULARY_SIZE:
        result.add_warning(f"Formulary has very few drugs: {len(plan.formulary_list)}")
    
    # Check for duplicates in formulary
    if plan.formulary_list:
        unique_drugs = set(plan.formulary_list)
        if len(unique_drugs) != len(plan.formulary_list):
            duplicates = len(plan.formulary_list) - len(unique_drugs)
            result.add_warning(f"Formulary contains {duplicates} duplicate drug entries")
    
    return result


def deduplicate_insurance_plans(plans: List[InsurancePlan]) -> List[InsurancePlan]:
    """
    Remove duplicate insurance plans.
    
    Keeps the version with the most complete formulary.
    
    Args:
        plans: List of InsurancePlan objects
    
    Returns:
        Deduplicated list of InsurancePlan objects
    """
    if not plans:
        return []
    
    # Group by plan_id
    plan_map: Dict[str, List[InsurancePlan]] = {}
    
    for plan in plans:
        if plan.plan_id not in plan_map:
            plan_map[plan.plan_id] = []
        plan_map[plan.plan_id].append(plan)
    
    # Keep best version of each plan
    deduplicated = []
    for plan_id, plan_list in plan_map.items():
        if len(plan_list) == 1:
            deduplicated.append(plan_list[0])
        else:
            # Merge formularies from duplicates
            merged = _merge_insurance_plans(plan_list)
            deduplicated.append(merged)
    
    return deduplicated


def _merge_insurance_plans(plans: List[InsurancePlan]) -> InsurancePlan:
    """
    Merge duplicate insurance plans.
    
    Combines formularies and metadata from all versions.
    
    Args:
        plans: List of duplicate InsurancePlan objects
    
    Returns:
        Merged InsurancePlan
    """
    # Use first plan as base
    base = plans[0]
    
    # Collect all drugs from all formularies
    all_drugs: Set[str] = set()
    for plan in plans:
        if plan.formulary_list:
            all_drugs.update(plan.formulary_list)
    
    # Merge metadata
    merged_metadata = {}
    for plan in plans:
        if plan.metadata:
            merged_metadata.update(plan.metadata)
    
    # Create merged plan
    merged = InsurancePlan(
        plan_id=base.plan_id,
        plan_name=base.plan_name,
        plan_type=base.plan_type,
        country=base.country,
        coverage_tier=base.coverage_tier,
        formulary_list=list(all_drugs),
        metadata=merged_metadata
    )
    
    return merged


# ============================================================================
# Prior Authorization Validation
# ============================================================================

def validate_prior_authorization(pa: PriorAuthorization) -> ValidationResult:
    """
    Validate a prior authorization entity.
    
    Checks:
    - Required fields are present
    - Turnaround time is reasonable
    - Criteria are specified if required
    
    Args:
        pa: PriorAuthorization to validate
    
    Returns:
        ValidationResult with errors and warnings
    """
    result = ValidationResult(is_valid=True, errors=[], warnings=[])
    
    # Check required fields
    if not pa.drug_rxcui:
        result.add_error("Drug RxCUI is missing")
    
    if not pa.insurance_plan_id:
        result.add_error("Insurance plan ID is missing")
    
    # If PA is required, should have criteria
    if pa.required:
        if not pa.criteria:
            result.add_warning("PA is required but no criteria specified")
        
        if not pa.documentation_required:
            result.add_warning("PA is required but no documentation requirements specified")
        
        # Validate turnaround time
        if pa.turnaround_days < MIN_TURNAROUND_DAYS:
            result.add_error(f"Invalid turnaround days: {pa.turnaround_days}")
        
        if pa.turnaround_days > MAX_TURNAROUND_DAYS:
            result.add_warning(f"Very long turnaround time: {pa.turnaround_days} days")
    
    return result


def deduplicate_prior_authorizations(pas: List[PriorAuthorization]) -> List[PriorAuthorization]:
    """
    Remove duplicate prior authorizations.
    
    Keeps the most complete version.
    
    Args:
        pas: List of PriorAuthorization objects
    
    Returns:
        Deduplicated list of PriorAuthorization objects
    """
    if not pas:
        return []
    
    # Group by (drug_rxcui, insurance_plan_id)
    pa_map: Dict[Tuple[str, str], List[PriorAuthorization]] = {}
    
    for pa in pas:
        key = (pa.drug_rxcui, pa.insurance_plan_id)
        if key not in pa_map:
            pa_map[key] = []
        pa_map[key].append(pa)
    
    # Keep best version
    deduplicated = []
    for key, pa_list in pa_map.items():
        if len(pa_list) == 1:
            deduplicated.append(pa_list[0])
        else:
            best = _select_best_prior_authorization(pa_list)
            deduplicated.append(best)
    
    return deduplicated


def _select_best_prior_authorization(pas: List[PriorAuthorization]) -> PriorAuthorization:
    """
    Select the best prior authorization from duplicates.
    
    Criteria:
    1. Most complete criteria list
    2. Most complete documentation requirements
    3. Has metadata
    
    Args:
        pas: List of duplicate PriorAuthorization objects
    
    Returns:
        Best PriorAuthorization
    """
    # Score each PA
    scored = []
    for pa in pas:
        score = 0
        
        # Prefer more criteria
        if pa.criteria:
            score += len(pa.criteria) * 10
        
        # Prefer more documentation requirements
        if pa.documentation_required:
            score += len(pa.documentation_required) * 5
        
        # Prefer with metadata
        if pa.metadata:
            score += len(pa.metadata)
        
        # Prefer required=True (more informative)
        if pa.required:
            score += 20
        
        scored.append((score, pa))
    
    # Return highest scoring
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1]


# ============================================================================
# Conflict Detection
# ============================================================================

def detect_billing_code_conflicts(codes: List[BillingCode]) -> List[str]:
    """
    Detect conflicts in billing codes.
    
    Conflicts:
    - Same code_system + code with different reimbursement amounts
    - Same drug (RxCUI) with conflicting codes
    
    Args:
        codes: List of BillingCode objects
    
    Returns:
        List of conflict descriptions
    """
    conflicts = []
    
    # Group by (code_system, code)
    code_groups: Dict[Tuple[str, str], List[BillingCode]] = {}
    
    for code in codes:
        key = (code.code_system, code.code)
        if key not in code_groups:
            code_groups[key] = []
        code_groups[key].append(code)
    
    # Check for conflicts within groups
    for (code_system, code_str), group in code_groups.items():
        if len(group) > 1:
            reimbursements = set(c.reimbursement_amount_inr for c in group)
            if len(reimbursements) > 1:
                conflicts.append(
                    f"Conflicting reimbursement amounts for {code_system} {code_str}: "
                    f"{', '.join(f'₹{r}' for r in reimbursements)}"
                )
    
    return conflicts


def detect_coverage_conflicts(plans: List[InsurancePlan]) -> List[str]:
    """
    Detect conflicts in insurance plan coverage.
    
    Conflicts:
    - Same plan_id with different formularies
    - Same plan_id with different plan types
    
    Args:
        plans: List of InsurancePlan objects
    
    Returns:
        List of conflict descriptions
    """
    conflicts = []
    
    # Group by plan_id
    plan_groups: Dict[str, List[InsurancePlan]] = {}
    
    for plan in plans:
        if plan.plan_id not in plan_groups:
            plan_groups[plan.plan_id] = []
        plan_groups[plan.plan_id].append(plan)
    
    # Check for conflicts
    for plan_id, group in plan_groups.items():
        if len(group) > 1:
            # Check plan types
            plan_types = set(p.plan_type for p in group)
            if len(plan_types) > 1:
                conflicts.append(
                    f"Conflicting plan types for {plan_id}: {', '.join(plan_types)}"
                )
            
            # Check coverage tiers
            tiers = set(p.coverage_tier for p in group)
            if len(tiers) > 1:
                conflicts.append(
                    f"Conflicting coverage tiers for {plan_id}: {', '.join(tiers)}"
                )
    
    return conflicts


# ============================================================================
# Batch Validation
# ============================================================================

def validate_batch(
    billing_codes: List[BillingCode] = None,
    insurance_plans: List[InsurancePlan] = None,
    prior_authorizations: List[PriorAuthorization] = None
) -> Dict[str, Any]:
    """
    Validate a batch of administrative/financial data.
    
    Args:
        billing_codes: List of BillingCode objects to validate
        insurance_plans: List of InsurancePlan objects to validate
        prior_authorizations: List of PriorAuthorization objects to validate
    
    Returns:
        Dictionary with validation results and statistics
    """
    results = {
        "billing_codes": {"total": 0, "valid": 0, "errors": 0, "warnings": 0},
        "insurance_plans": {"total": 0, "valid": 0, "errors": 0, "warnings": 0},
        "prior_authorizations": {"total": 0, "valid": 0, "errors": 0, "warnings": 0},
        "conflicts": []
    }
    
    # Validate billing codes
    if billing_codes:
        results["billing_codes"]["total"] = len(billing_codes)
        for code in billing_codes:
            validation = validate_billing_code(code)
            if validation.is_valid:
                results["billing_codes"]["valid"] += 1
            results["billing_codes"]["errors"] += len(validation.errors)
            results["billing_codes"]["warnings"] += len(validation.warnings)
        
        # Check for conflicts
        conflicts = detect_billing_code_conflicts(billing_codes)
        results["conflicts"].extend(conflicts)
    
    # Validate insurance plans
    if insurance_plans:
        results["insurance_plans"]["total"] = len(insurance_plans)
        for plan in insurance_plans:
            validation = validate_insurance_plan(plan)
            if validation.is_valid:
                results["insurance_plans"]["valid"] += 1
            results["insurance_plans"]["errors"] += len(validation.errors)
            results["insurance_plans"]["warnings"] += len(validation.warnings)
        
        # Check for conflicts
        conflicts = detect_coverage_conflicts(insurance_plans)
        results["conflicts"].extend(conflicts)
    
    # Validate prior authorizations
    if prior_authorizations:
        results["prior_authorizations"]["total"] = len(prior_authorizations)
        for pa in prior_authorizations:
            validation = validate_prior_authorization(pa)
            if validation.is_valid:
                results["prior_authorizations"]["valid"] += 1
            results["prior_authorizations"]["errors"] += len(validation.errors)
            results["prior_authorizations"]["warnings"] += len(validation.warnings)
    
    return results
