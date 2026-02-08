"""
Predicate Whitelist
===================

ONLY these 10 predicates are allowed in Phase 0.
Any attempt to use other predicates will be rejected.

DO NOT add new predicates without team consensus and documentation.
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


@dataclass
class Predicate:
    """Represents an allowed relationship predicate."""
    
    name: str
    description: str
    domain: str  # Subject entity type
    range: str  # Object entity type
    inverse: Optional[str] = None  # Inverse predicate name, if applicable
    
    def validate_triple(self, subject_type: str, object_type: str) -> bool:
        """
        Validate that a triple (subject, predicate, object) is type-safe.
        
        Args:
            subject_type: Entity type of the subject
            object_type: Entity type of the object
            
        Returns:
            True if valid, raises ValueError if invalid
        """
        if subject_type != self.domain:
            raise ValueError(
                f"Invalid subject type for {self.name}: "
                f"expected {self.domain}, got {subject_type}"
            )
        
        if object_type != self.range:
            raise ValueError(
                f"Invalid object type for {self.name}: "
                f"expected {self.range}, got {object_type}"
            )
        
        return True


# ============================================================================
# ALLOWED PREDICATES (Phase 0 Whitelist)
# ============================================================================

ALLOWED_PREDICATES: Dict[str, Predicate] = {
    "has_active_ingredient": Predicate(
        name="has_active_ingredient",
        description="Links a Drug to its active pharmaceutical ingredient(s)",
        domain="Drug",
        range="ActiveIngredient",
        inverse="is_active_ingredient_of"
    ),
    
    "has_salt_form": Predicate(
        name="has_salt_form",
        description="Links a DrugMolecule to its salt or ester forms (1-to-many)",
        domain="DrugMolecule",
        range="SaltForm",
        inverse="is_salt_form_of"
    ),
    
    "targets": Predicate(
        name="targets",
        description="Links a Drug or ActiveIngredient to a biological target",
        domain="Drug|ActiveIngredient",  # Multiple allowed domains
        range="BiologicalTarget",
        inverse="is_targeted_by"
    ),
    
    "modulates_pathway": Predicate(
        name="modulates_pathway",
        description="Links a Drug or ActiveIngredient to a biological pathway it affects",
        domain="Drug|ActiveIngredient",
        range="Pathway",
        inverse="is_modulated_by"
    ),
    
    "approved_for": Predicate(
        name="approved_for",
        description="Links a Drug to a Condition it is approved to treat",
        domain="Drug",
        range="Condition",
        inverse="is_approved_treatment_for"
    ),
    
    "contraindicated_in": Predicate(
        name="contraindicated_in",
        description="Links a Drug to a Condition where it should not be used",
        domain="Drug",
        range="Condition",
        inverse="contraindicates"
    ),
    
    "studied_in": Predicate(
        name="studied_in",
        description="Links a Drug to a ClinicalTrial investigating it",
        domain="Drug",
        range="ClinicalTrial",
        inverse="studies"
    ),
    
    "guideline_recommended_for": Predicate(
        name="guideline_recommended_for",
        description="Links a Drug to clinical guidelines that recommend its use",
        domain="Drug",
        range="Guideline",
        inverse="recommends"
    ),
    
    # ============================================================================
    # PHASE 2 PREDICATES — MOA & Pharmacology
    # ============================================================================
    
    "has_moa": Predicate(
        name="has_moa",
        description="PHASE 2: Links a DrugMolecule to its mechanism of action fact",
        domain="DrugMolecule",
        range="MOAFact",
        inverse="is_moa_of"
    ),
    
    "moa_targets": Predicate(
        name="moa_targets",
        description="PHASE 2: Links an MOAFact to the BiologicalTarget it describes (interaction_type stored on MOAFact)",
        domain="MOAFact",
        range="BiologicalTarget",
        inverse="is_targeted_by_moa"
    ),
    
    "moa_affects_pathway": Predicate(
        name="moa_affects_pathway",
        description="PHASE 2: Links an MOAFact to the Pathway it describes",
        domain="MOAFact",
        range="Pathway",
        inverse="is_affected_by_moa"
    ),
    
    # ============================================================================
    # PHASE 3 PREDICATES — Evidence & Trials (FACT-BASED ONLY)
    # ============================================================================
    
    "used_in": Predicate(
        name="used_in",
        description="PHASE 3: Links a Brand to a ClinicalTrial (rare, but allowed for brand-aware trials)",
        domain="Brand",
        range="ClinicalTrial",
        inverse="uses_brand"
    ),
    
    "has_outcome": Predicate(
        name="has_outcome",
        description="PHASE 3: Links a ClinicalTrial to a measured TrialOutcome (NO interpretations)",
        domain="ClinicalTrial",
        range="TrialOutcome",
        inverse="is_outcome_of"
    ),
    
    "based_on": Predicate(
        name="based_on",
        description="PHASE 3: Links an EvidenceStatement to the ClinicalTrial or study it references",
        domain="EvidenceStatement",
        range="ClinicalTrial",
        inverse="supports_evidence"
    ),
    
    "comparator_drug": Predicate(
        name="comparator_drug",
        description="PHASE 3: Links a ClinicalTrial to a comparator drug (for RCTs)",
        domain="ClinicalTrial",
        range="DrugMolecule",
        inverse="is_comparator_in"
    ),
    
    # ============================================================================
    # PHASE 4 PREDICATES — Clinical Guidelines & India Context (FACTUAL ONLY)
    # ============================================================================
    
    "has_recommendation": Predicate(
        name="has_recommendation",
        description="PHASE 4: Links a Guideline to a specific GuidelineRecommendation",
        domain="Guideline",
        range="GuidelineRecommendation",
        inverse="is_recommendation_in"
    ),
    
    "recommends_drug": Predicate(
        name="recommends_drug",
        description="PHASE 4: Links a GuidelineRecommendation to a DrugMolecule",
        domain="GuidelineRecommendation",
        range="DrugMolecule",
        inverse="is_recommended_by"
    ),
    
    "applies_to_condition": Predicate(
        name="applies_to_condition",
        description="PHASE 4: Links a GuidelineRecommendation to a Condition",
        domain="GuidelineRecommendation",
        range="Condition",
        inverse="has_guideline_recommendation"
    ),
    
    "has_india_context": Predicate(
        name="has_india_context",
        description="PHASE 4: Links a DrugMolecule to its India-specific context (NLEM, cost, availability)",
        domain="DrugMolecule",
        range="IndiaContext",
        inverse="is_india_context_for"
    ),
    
    "supports_recommendation": Predicate(
        name="supports_recommendation",
        description="PHASE 4: Links an EvidenceStatement (from Phase 3) to a GuidelineRecommendation it supports",
        domain="EvidenceStatement",
        range="GuidelineRecommendation",
        inverse="is_supported_by"
    ),
    
    # PHASE 5: Regulatory predicates
    "has_regulatory_status": Predicate(
        name="has_regulatory_status",
        description="PHASE 5: Links a DrugMolecule to its Approval status in a specific country",
        domain="DrugMolecule",
        range="Approval",
        inverse="regulates"
    ),
    
    "approved_for_indication": Predicate(
        name="approved_for_indication",
        description="PHASE 5: Links an Approval to a Condition it is approved to treat",
        domain="Approval",
        range="Condition",
        inverse="has_approved_drug"
    ),
    
    "restricted_for_indication": Predicate(
        name="restricted_for_indication",
        description="PHASE 5: Links an Approval to a Condition where the drug is restricted or contraindicated",
        domain="Approval",
        range="Condition",
        inverse="has_restricted_drug"
    ),
}


# ============================================================================
# Validation Functions
# ============================================================================

def validate_predicate(predicate_name: str) -> bool:
    """
    Validate that a predicate is in the allowed whitelist.
    
    Args:
        predicate_name: Name of the predicate to validate
        
    Returns:
        True if valid, raises ValueError if not allowed
    """
    if predicate_name not in ALLOWED_PREDICATES:
        allowed_list = ", ".join(ALLOWED_PREDICATES.keys())
        raise ValueError(
            f"Predicate '{predicate_name}' is not in the Phase 0 whitelist. "
            f"Allowed predicates: {allowed_list}"
        )
    return True


def validate_triple(subject_type: str, predicate_name: str, object_type: str) -> bool:
    """
    Validate a complete triple for type safety.
    
    Args:
        subject_type: Entity type of the subject
        predicate_name: Predicate name
        object_type: Entity type of the object
        
    Returns:
        True if valid, raises ValueError if invalid
    """
    # First check if predicate is allowed
    validate_predicate(predicate_name)
    
    # Get the predicate definition
    predicate = ALLOWED_PREDICATES[predicate_name]
    
    # Handle multiple allowed domains (e.g., "Drug|ActiveIngredient")
    allowed_domains = predicate.domain.split("|")
    
    if subject_type not in allowed_domains:
        raise ValueError(
            f"Invalid subject type for predicate '{predicate_name}': "
            f"expected one of {allowed_domains}, got {subject_type}"
        )
    
    if object_type != predicate.range:
        raise ValueError(
            f"Invalid object type for predicate '{predicate_name}': "
            f"expected {predicate.range}, got {object_type}"
        )
    
    return True


def get_allowed_predicates_for_domain(domain: str) -> List[str]:
    """
    Get all predicates that can have the given entity type as subject.
    
    Args:
        domain: Entity type (e.g., "Drug", "ActiveIngredient")
        
    Returns:
        List of predicate names
    """
    result = []
    for name, predicate in ALLOWED_PREDICATES.items():
        allowed_domains = predicate.domain.split("|")
        if domain in allowed_domains:
            result.append(name)
    return result


def get_allowed_object_types_for_predicate(predicate_name: str) -> str:
    """
    Get the allowed object type for a predicate.
    
    Args:
        predicate_name: Name of the predicate
        
    Returns:
        The allowed object entity type
    """
    validate_predicate(predicate_name)
    return ALLOWED_PREDICATES[predicate_name].range


def print_predicate_summary() -> None:
    """Print a human-readable summary of all allowed predicates."""
    print("=" * 80)
    print("ALLOWED PREDICATES (Phase 0)")
    print("=" * 80)
    print("\n⚠️  ONLY these 10 predicates are allowed. Any others will be rejected.\n")
    
    for i, (name, pred) in enumerate(ALLOWED_PREDICATES.items(), 1):
        print(f"{i}. {name}")
        print(f"   Description: {pred.description}")
        print(f"   Domain (subject): {pred.domain}")
        print(f"   Range (object): {pred.range}")
        if pred.inverse:
            print(f"   Inverse: {pred.inverse}")
        print()


# ============================================================================
# Phase 6: Administrative/Financial Predicates (Future-Proofing Hooks)
# ============================================================================

ALLOWED_PREDICATES["has_billing_code"] = Predicate(
    name="has_billing_code",
    description="Links a Drug to its billing/reimbursement code (PHASE 6 HOOK)",
    domain="Drug",
    range="BillingCode",
    inverse="is_billing_code_for"
)

ALLOWED_PREDICATES["covered_by"] = Predicate(
    name="covered_by",
    description="Links a Drug to an insurance plan that covers it (PHASE 6 HOOK)",
    domain="Drug",
    range="InsurancePlan",
    inverse="covers"
)

ALLOWED_PREDICATES["requires_prior_authorization"] = Predicate(
    name="requires_prior_authorization",
    description="Links a Drug to prior authorization requirements (PHASE 6 HOOK)",
    domain="Drug",
    range="PriorAuthorization",
    inverse="prior_auth_for"
)


# ============================================================================
# Predicate Usage Examples
# ============================================================================

USAGE_EXAMPLES = {
    "has_active_ingredient": [
        ("Drug[rxcui=198440]", "has_active_ingredient", "ActiveIngredient[inn=metoprolol]"),
        ("Drug[rxcui=153165]", "has_active_ingredient", "ActiveIngredient[inn=lisinopril]"),
    ],
    "has_salt_form": [
        ("DrugMolecule[molecule_id=CHEMBL123456]", "has_salt_form", "SaltForm[inn_salt=metoprolol_tartrate]"),
        ("DrugMolecule[molecule_id=CHEMBL123456]", "has_salt_form", "SaltForm[inn_salt=metoprolol_succinate]"),
    ],
    "has_brand": [
        ("DrugMolecule[molecule_id=CHEMBL123456]", "has_brand", "Brand[brand_id=LOPRESSOR_NOVARTIS_US]"),
        ("DrugMolecule[molecule_id=CHEMBL123456]", "has_brand", "Brand[brand_id=BETALOC_ASTRAZENECA_IN]"),
    ],
    "manufactured_by": [
        ("Brand[brand_id=LOPRESSOR_NOVARTIS_US]", "manufactured_by", "Manufacturer[manufacturer_id=NOVARTIS]"),
    ],
    "targets": [
        ("ActiveIngredient[inn=metoprolol]", "targets", "BiologicalTarget[uniprot_id=P08588]"),
    ],
    "modulates_pathway": [
        ("Drug[rxcui=198440]", "modulates_pathway", "Pathway[pathway_id=R-HSA-392518]"),
    ],
    "approved_for": [
        ("Drug[rxcui=198440]", "approved_for", "Condition[icd10=I50.1]"),
    ],
    "contraindicated_in": [
        ("Drug[rxcui=198440]", "contraindicated_in", "Condition[icd10=I44.2]"),
    ],
    "studied_in": [
        ("Drug[rxcui=198440]", "studied_in", "ClinicalTrial[nct_id=NCT04567890]"),
    ],
    "guideline_recommended_for": [
        ("Drug[rxcui=198440]", "guideline_recommended_for", "Guideline[guideline_id=ACC_AHA_2019_HF]"),
    ],
    "has_moa": [
        ("DrugMolecule[rxcui=221124]", "has_moa", "MOAFact[moa_fact_id=abc123]"),
    ],
    "moa_targets": [
        ("MOAFact[moa_fact_id=abc123]", "moa_targets", "BiologicalTarget[uniprot_id=P08588]"),
    ],
    "moa_affects_pathway": [
        ("MOAFact[moa_fact_id=abc123]", "moa_affects_pathway", "Pathway[pathway_id=R-HSA-392518]"),
    ],
    # Phase 6 examples (future-proofing)
    "has_billing_code": [
        ("Drug[rxcui=198440]", "has_billing_code", "BillingCode[billing_code_id=HCPCS_J0171]"),
    ],
    "covered_by": [
        ("Drug[rxcui=198440]", "covered_by", "InsurancePlan[plan_id=CGHS]"),
        ("Drug[rxcui=198440]", "covered_by", "InsurancePlan[plan_id=PMJAY]"),
    ],
    "requires_prior_authorization": [
        ("Drug[rxcui=198440]", "requires_prior_authorization", "PriorAuthorization[auth_id=pa_198440_CGHS]"),
    ],
}


def get_example_usage(predicate_name: str) -> List[Tuple[str, str, str]]:
    """Get example usage for a predicate."""
    return USAGE_EXAMPLES.get(predicate_name, [])
