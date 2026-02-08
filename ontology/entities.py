"""
Canonical Entity Types
======================

These 10 entity types form the complete ontology for Phase 0.
Each entity has a canonical ID requirement enforced at runtime.

DO NOT add new entity types without team consensus.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from abc import ABC, abstractmethod


class BaseEntity(ABC):
    """Base class for all canonical entities."""
    
    @abstractmethod
    def get_canonical_id(self) -> str:
        """Return the canonical identifier for this entity."""
        pass
    
    @abstractmethod
    def get_entity_type(self) -> str:
        """Return the entity type name."""
        pass
    
    def validate(self) -> bool:
        """Validate that the entity has required fields."""
        canonical_id = self.get_canonical_id()
        if not canonical_id or not canonical_id.strip():
            raise ValueError(f"{self.get_entity_type()} must have a canonical ID")
        return True


@dataclass
class DrugMolecule(BaseEntity):
    """
    Represents a drug molecule at the scientific level (canonical science node).
    This is the highest-level abstraction of a drug.
    Canonical ID: RxNorm RxCUI
    
    PHASE 1: This is your molecule truth anchor.
    """
    rxcui: str  # RxNorm RxCUI (canonical ID)
    inn_name: str  # WHO International Nonproprietary Name
    molecule_class: Optional[str] = None  # e.g., "beta-blocker", "-mab", "-nib"
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.rxcui
    
    def get_entity_type(self) -> str:
        return "DrugMolecule"


@dataclass
class Drug(BaseEntity):
    """
    Represents a drug product.
    Canonical ID: RxNorm RxCUI
    """
    rxcui: str  # RxNorm Concept Unique Identifier
    name: str
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.rxcui
    
    def get_entity_type(self) -> str:
        return "Drug"


@dataclass
class ActiveIngredient(BaseEntity):
    """
    Represents an active pharmaceutical ingredient.
    Canonical ID: WHO INN (International Nonproprietary Name)
    """
    inn: str  # WHO International Nonproprietary Name
    name: str
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.inn
    
    def get_entity_type(self) -> str:
        return "ActiveIngredient"


@dataclass
class SaltForm(BaseEntity):
    """
    Represents a salt or ester form of a drug molecule.
    Canonical ID: WHO INN + salt suffix
    
    PHASE 1: India-critical for differentiating tartrate vs succinate, etc.
    CARDINALITY: DrugMolecule 1 ──> * SaltForm
    """
    salt_name: str  # Salt designation (e.g., "metoprolol_tartrate")
    name: str
    molecular_variant_of: str  # RxCUI of parent DrugMolecule
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.salt_name
    
    def get_entity_type(self) -> str:
        return "SaltForm"


@dataclass
class BiologicalTarget(BaseEntity):
    """
    Represents a biological target (protein, receptor, etc.).
    Canonical ID: UniProt ID
    """
    uniprot_id: str  # UniProt Accession Number
    name: str
    target_type: Optional[str] = None  # e.g., "receptor", "enzyme", "transporter"
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.uniprot_id
    
    def get_entity_type(self) -> str:
        return "BiologicalTarget"


@dataclass
class Brand(BaseEntity):
    """
    Represents a brand name for a drug (India + global).
    Canonical ID: Brand name + manufacturer ID + country
    
    PHASE 1: Market reality. Each brand resolves to molecule + salt.
    CARDINALITY: DrugMolecule 1 ──> * Brand
                 Brand 1 ──> 1 Manufacturer
    FDC SUPPORT: Brand can contain multiple SaltForm (via relationships)
    """
    brand_id: str  # Generated: {brand_name}_{manufacturer_id}_{country}
    brand_name: str
    manufacturer_id: str  # Reference to Manufacturer (canonical ID)
    marketed_country: str  # ISO 3166-1 alpha-2 code (default: "IN" for India)
    formulation: Optional[str] = None  # e.g., "tablet", "injection", "syrup"
    strength: Optional[str] = None  # e.g., "500mg", "10mg/5ml"
    is_fdc: bool = False  # True if Fixed-Dose Combination
    
    # Phase 1 confidence metadata
    source_count: int = 0  # How many sources verified this mapping
    inn_verified: bool = False  # WHO INN check passed
    rxnorm_verified: bool = False  # RxNorm lookup succeeded
    
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.brand_id
    
    def get_entity_type(self) -> str:
        return "Brand"
    
    @staticmethod
    def generate_id(brand_name: str, manufacturer_id: str, country: str) -> str:
        """
        Generate a canonical brand ID.
        Format: BRAND_MANUFACTURER_COUNTRY (e.g., "LOPRESSOR_NOVARTIS_US")
        """
        clean_brand = brand_name.replace(" ", "_").upper()
        clean_mfr = manufacturer_id.replace(" ", "_").upper()
        return f"{clean_brand}_{clean_mfr}_{country.upper()}"


@dataclass
class Manufacturer(BaseEntity):
    """
    Represents a pharmaceutical manufacturer.
    Canonical ID: Normalized company name
    
    PHASE 1: Simple manufacturer tracking for Indian pharma companies.
    """
    manufacturer_id: str  # Normalized company name (e.g., "CIPLA", "SUN_PHARMA")
    name: str  # Full company name
    country: str  # Primary country of operation (ISO 3166-1 alpha-2, default "IN")
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.manufacturer_id
    
    def get_entity_type(self) -> str:
        return "Manufacturer"


@dataclass
class Pathway(BaseEntity):
    """
    Represents a biological pathway.
    Canonical ID: Pathway database ID (e.g., Reactome, KEGG)
    """
    pathway_id: str  # e.g., "R-HSA-109582" (Reactome)
    name: str
    source: str  # e.g., "Reactome", "KEGG"
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.pathway_id
    
    def get_entity_type(self) -> str:
        return "Pathway"


@dataclass
class Condition(BaseEntity):
    """
    Represents a medical condition or disease.
    Canonical ID: ICD-10 code (primary) + SNOMED CT (secondary)
    """
    icd10: str  # ICD-10 code
    snomed: Optional[str] = None  # SNOMED CT code
    name: str = ""
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        # Primary canonical ID is ICD-10
        return self.icd10
    
    def get_entity_type(self) -> str:
        return "Condition"


@dataclass
class ClinicalTrial(BaseEntity):
    """
    PHASE 3: Clinical trial entity (FACT-BASED ONLY).
    
    Represents a clinical trial from ClinicalTrials.gov.
    NO interpretations, NO conclusions, ONLY measured data.
    
    Canonical ID: NCT ID (ClinicalTrials.gov)
    
    Example:
        ClinicalTrial(
            nct_id="NCT01234567",
            title="Metoprolol vs Placebo in Hypertension",
            phase="Phase 3",
            population="Adults with hypertension (n=500)",
            condition="Hypertension"
        )
    """
    nct_id: str  # NCT identifier (e.g., "NCT04567890")
    title: str
    phase: Optional[str] = None  # e.g., "Phase 3", "Phase 2/3"
    population: Optional[str] = None  # e.g., "Adults with hypertension", "Children 6-12"
    condition: Optional[str] = None  # Primary condition studied
    status: Optional[str] = None  # e.g., "Completed", "Recruiting"
    start_date: Optional[str] = None  # ISO format
    completion_date: Optional[str] = None  # ISO format
    sponsor: Optional[str] = None  # Primary sponsor
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.nct_id
    
    def get_entity_type(self) -> str:
        return "ClinicalTrial"


@dataclass
class TrialOutcome(BaseEntity):
    """
    PHASE 3: Trial outcome/endpoint (MEASUREMENTS ONLY).
    
    Stores ONLY factual measurements from trials.
    NO interpretations like "superior" or "better than".
    
    Canonical ID: Hash of (trial_nct_id, endpoint, value)
    
    ALLOWED content:
      ✅ endpoint: "Reduction in systolic BP"
      ✅ value: "-12.4 mmHg"
      ✅ p_value: 0.03
      ✅ confidence_interval: "95% CI: [-15.2, -9.6]"
    
    FORBIDDEN content:
      ❌ "Drug A is better than Drug B"
      ❌ "Superior efficacy"
      ❌ Any ranking or recommendation
    
    Example:
        TrialOutcome(
            outcome_id="abc123...",
            trial_nct_id="NCT01234567",
            endpoint="Reduction in systolic BP",
            value="-12.4 mmHg",
            p_value=0.03,
            confidence_interval="95% CI: [-15.2, -9.6]"
        )
    """
    outcome_id: str  # Hash-based unique ID
    trial_nct_id: str  # Reference to ClinicalTrial
    endpoint: str  # Primary or secondary endpoint description
    value: Any  # Measured value (float, str, or dict for complex results)
    p_value: Optional[float] = None  # Statistical significance
    confidence_interval: Optional[str] = None  # e.g., "95% CI: [1.2, 3.4]"
    sample_size: Optional[int] = None  # Number of participants in this arm
    arm_name: Optional[str] = None  # e.g., "Metoprolol 50mg", "Placebo"
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.outcome_id
    
    def get_entity_type(self) -> str:
        return "TrialOutcome"
    
    @staticmethod
    def generate_id(trial_nct_id: str, endpoint: str, value: str) -> str:
        """Generate unique outcome ID from trial + endpoint + value"""
        import hashlib
        content = f"{trial_nct_id}|{endpoint}|{str(value)}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]


@dataclass
class Guideline(BaseEntity):
    """
    PHASE 4: Clinical guideline document (India + Global).
    
    Represents a clinical guideline from authoritative bodies.
    A guideline contains multiple recommendations.
    
    Canonical ID: Source + Year + Topic hash (e.g., "ICMR_2020_HYPERTENSION")
    
    Example:
        Guideline(
            guideline_id="ICMR_2020_HYPERTENSION",
            title="ICMR Guidelines for Management of Hypertension",
            source="ICMR",
            year=2020,
            condition="Hypertension",
            country="IN",
            url="https://main.icmr.nic.in/..."
        )
    """
    guideline_id: str  # Generated from source + year + topic
    title: str
    source: str  # e.g., "ICMR", "CSI", "WHO", "NICE", "AHA/ACC"
    year: int
    condition: Optional[str] = None  # Primary condition addressed
    country: Optional[str] = None  # "IN" for India, "GLOBAL" for WHO/NICE
    url: Optional[str] = None  # Source URL
    publication_date: Optional[str] = None  # ISO format
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.guideline_id
    
    def get_entity_type(self) -> str:
        return "Guideline"
    
    @staticmethod
    def generate_id(source: str, year: int, topic: str) -> str:
        """
        Generate a canonical guideline ID.
        Format: SOURCE_YEAR_TOPIC (e.g., "ICMR_2020_HYPERTENSION")
        """
        clean_source = source.replace("/", "_").replace(" ", "_").upper()
        clean_topic = topic.replace(" ", "_").upper()
        return f"{clean_source}_{year}_{clean_topic}"


@dataclass
class GuidelineRecommendation(BaseEntity):
    """
    PHASE 4: Specific recommendation within a guideline (NO INTERPRETATION).
    
    Represents a single clinical recommendation from a guideline.
    MUST contain only factual text from the guideline - NO additions.
    
    Canonical ID: Hash of (guideline_id, recommendation_text, drug_rxcui)
    
    ALLOWED content:
      ✅ recommendation_text: Exact text from guideline
      ✅ line_of_therapy: "first-line", "second-line", "alternative"
      ✅ recommendation_class: "Class I", "Class IIa", "Class IIb", "Class III"
      ✅ evidence_level: "Level A", "Level B", "Level C"
      ✅ population: Target population (e.g., "adults with hypertension")
    
    FORBIDDEN content:
      ❌ "This is the best drug"
      ❌ Any ranking or comparison not in original guideline
      ❌ Any interpretation of the recommendation
    
    Example:
        GuidelineRecommendation(
            recommendation_id="abc123...",
            guideline_id="ICMR_2020_HYPERTENSION",
            recommendation_text="Beta-blockers are recommended as first-line therapy in hypertension with coronary artery disease",
            drug_rxcui="6918",  # metoprolol
            line_of_therapy="first-line",
            recommendation_class="Class I",
            evidence_level="Level A",
            population="adults with hypertension and CAD"
        )
    """
    recommendation_id: str  # Hash-based unique ID
    guideline_id: str  # Reference to Guideline
    recommendation_text: str  # Exact text from guideline (NO modifications)
    drug_rxcui: Optional[str] = None  # Reference to DrugMolecule (if drug-specific)
    drug_class: Optional[str] = None  # e.g., "beta-blockers" (if class-level recommendation)
    line_of_therapy: Optional[str] = None  # "first-line", "second-line", "alternative"
    recommendation_class: Optional[str] = None  # "Class I", "Class IIa", "Class IIb", "Class III"
    evidence_level: Optional[str] = None  # "Level A", "Level B", "Level C"
    population: Optional[str] = None  # Target population
    condition: Optional[str] = None  # Specific condition
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.recommendation_id
    
    def get_entity_type(self) -> str:
        return "GuidelineRecommendation"
    
    @staticmethod
    def generate_id(guideline_id: str, recommendation_text: str, drug_rxcui: Optional[str] = None) -> str:
        """Generate unique recommendation ID from guideline + text + drug"""
        import hashlib
        drug_str = drug_rxcui or "NO_DRUG"
        content = f"{guideline_id}|{recommendation_text}|{drug_str}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]


@dataclass
class IndiaContext(BaseEntity):
    """
    PHASE 4: India-specific context for a drug (FACTUAL ONLY).
    
    Captures India-specific information about drug availability,
    cost, and regulatory status. NO interpretations or recommendations.
    
    Canonical ID: DrugMolecule RxCUI + "_INDIA"
    
    ALLOWED content:
      ✅ is_on_nlem: Boolean (Essential Medicines List status)
      ✅ nlem_year: Year of NLEM inclusion
      ✅ generic_available: Boolean fact
      ✅ cost_inr_per_month: Concrete verified price ONLY (not estimated)
      ✅ common_brands: List of brand names
    
    FORBIDDEN content:
      ❌ "This drug is affordable" (subjective)
      ❌ "Best value" or "recommended generic"
      ❌ Any cost comparison or recommendation
    
    Example:
        IndiaContext(
            context_id="6918_INDIA",
            drug_rxcui="6918",  # metoprolol
            is_on_nlem=True,
            nlem_year=2022,
            nlem_category="Cardiovascular",
            generic_available=True,
            cost_inr_per_month=None,  # Concrete price required, not available in sample data
            common_brands=["Metolar", "Betaloc", "Metolar-XR"]
        )
    """
    context_id: str  # RxCUI + "_INDIA"
    drug_rxcui: str  # Reference to DrugMolecule
    
    # NLEM status (factual)
    is_on_nlem: bool = False  # Is drug on National List of Essential Medicines?
    nlem_year: Optional[int] = None  # Year of NLEM inclusion
    nlem_category: Optional[str] = None  # NLEM therapeutic category
    
    # Availability (factual)
    generic_available: bool = False  # Are generics available in India?
    
    # Cost (concrete prices ONLY - NO estimation)
    cost_inr_per_month: Optional[float] = None  # Actual verified cost in INR (not estimated)
    cost_source: Optional[str] = None  # Where cost data came from (must be verifiable source)
    cost_date: Optional[str] = None  # When cost was recorded
    
    # Brands (factual list)
    common_brands: Optional[List[str]] = None  # Common Indian brand names
    
    # Regulatory (factual)
    cdsco_approved: bool = False  # CDSCO (India FDA) approval status
    cdsco_approval_date: Optional[str] = None
    
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.context_id
    
    def get_entity_type(self) -> str:
        return "IndiaContext"
    
    @staticmethod
    def generate_id(drug_rxcui: str) -> str:
        """Generate India context ID for a drug"""
        return f"{drug_rxcui}_INDIA"


@dataclass
class RegulatoryApproval(BaseEntity):
    """
    Represents a regulatory approval event.
    Canonical ID: Agency + Drug RxCUI + Date
    """
    approval_id: str  # e.g., "FDA_123456_20201215"
    agency: str  # e.g., "FDA", "EMA"
    drug_rxcui: str  # Reference to Drug
    approval_date: str  # ISO format YYYYMMDD
    indication: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.approval_id
    
    def get_entity_type(self) -> str:
        return "RegulatoryApproval"
    
    @staticmethod
    def generate_id(agency: str, drug_rxcui: str, approval_date: str) -> str:
        """
        Generate a canonical approval ID.
        Format: AGENCY_RXCUI_YYYYMMDD
        """
        return f"{agency.upper()}_{drug_rxcui}_{approval_date}"


@dataclass
class EvidenceStatement(BaseEntity):
    """
    PHASE 3: Clinical evidence statement (PROVENANCE REQUIRED).
    
    Links entities with traceable evidence sources.
    Must contain ONLY facts, never interpretations.
    
    Canonical ID: Hash of (subject, predicate, object, source)
    
    Allowed source_types in Phase 3:
      - "clinical_trial" (NCT ID)
      - "meta_analysis" (PMID)
      - "rct" (PMID)
    
    Example:
        EvidenceStatement(
            statement_id="def456...",
            subject_id="6918",  # Metoprolol RxCUI
            predicate="studied_in",
            object_id="NCT01234567",
            source="ClinicalTrials.gov",
            source_type="clinical_trial",
            source_id="NCT01234567",
            description="Phase 3 RCT in hypertension"
        )
    """
    statement_id: str  # Hash-based unique ID
    subject_id: str  # Canonical ID of subject entity
    predicate: str  # Must be from ALLOWED_PREDICATES
    object_id: str  # Canonical ID of object entity
    source: str  # e.g., "ClinicalTrials.gov", "PubMed"
    source_type: Optional[str] = None  # "clinical_trial", "meta_analysis", "rct"
    source_id: Optional[str] = None  # NCT ID or PMID
    description: Optional[str] = None  # Factual description ONLY
    evidence_level: Optional[str] = None  # e.g., "high", "medium", "low"
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.statement_id
    
    def get_entity_type(self) -> str:
        return "EvidenceStatement"
    
    @staticmethod
    def generate_id(subject_id: str, predicate: str, object_id: str, source: str) -> str:
        """
        Generate a canonical evidence statement ID using SHA-256 hash.
        """
        import hashlib
        content = f"{subject_id}|{predicate}|{object_id}|{source}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]


@dataclass
class MOAFact(BaseEntity):
    """
    PHASE 2: Mechanism of Action fact with provenance.
    
    Represents a single MOA claim about a DrugMolecule with full traceability.
    This is the PRIMARY entity for Phase 2 - captures biology + source.
    
    Canonical ID: Hash of (drug_rxcui, target_id, interaction_type, source_id)
    
    Design rationale:
    - Interaction type stored HERE, not on BiologicalTarget (keeps target reusable)
    - Source provenance mandatory (openFDA/DailyMed/PubMed required)
    - Confidence scoring enables quality filtering
    
    Example:
        DrugMolecule(metoprolol) 
        → MOAFact(interaction_type="inhibits", confidence=0.9, source="openFDA:SPL123")
        → BiologicalTarget(beta-1 receptor)
    """
    moa_fact_id: str  # Hash-based unique ID
    drug_rxcui: str  # Reference to DrugMolecule (canonical ID)
    target_id: Optional[str] = None  # Reference to BiologicalTarget (uniprot_id), nullable for pathway-only MOA
    pathway_id: Optional[str] = None  # Reference to Pathway, nullable for target-only MOA
    
    # MOA semantics (the "how")
    interaction_type: str = "unspecified"  # "inhibits", "activates", "blocks", "agonizes", "antagonizes", "modulates"
    
    # Provenance (the "where from")
    source: str = "unknown"  # "openFDA", "DailyMed", "PubMed"
    source_id: str = ""  # SPL ID, PMID, etc.
    source_date: Optional[str] = None  # ISO format date
    
    # Quality metadata
    confidence: float = 0.0  # 0.0 to 1.0
    extraction_method: Optional[str] = None  # "structured_field", "nlp_extraction", "manual_curation"
    
    # Raw text (for verification)
    raw_moa_text: Optional[str] = None  # Original MOA text from source
    
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        return self.moa_fact_id
    
    def get_entity_type(self) -> str:
        return "MOAFact"
    
    @staticmethod
    def generate_id(drug_rxcui: str, target_id: Optional[str], interaction_type: str, source_id: str) -> str:
        """
        Generate a canonical MOA fact ID using SHA-256 hash.
        This prevents duplicate MOA facts from same source.
        """
        import hashlib
        target_str = target_id or "NO_TARGET"
        content = f"{drug_rxcui}|{target_str}|{interaction_type}|{source_id}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def is_high_confidence(self) -> bool:
        """Check if this MOA fact meets high confidence threshold."""
        return self.confidence >= 0.7
    
    def is_from_regulatory_source(self) -> bool:
        """Check if this comes from a regulatory authority (FDA/EMA)."""
        return self.source.lower() in ["openfda", "dailymed", "ema"]


@dataclass
class Approval(BaseEntity):
    """
    Regulatory approval for a drug in a specific country.
    
    PHASE 5: India Regulatory Anchoring
    
    Design principle: Same Drug node, different Approval nodes.
    NO duplication of drug entities.
    
    Example:
        Drug (Metoprolol RxCUI:6918)
          → has_regulatory_status → Approval (India, CDSCO)
          → has_regulatory_status → Approval (USA, FDA)
    """
    approval_id: str  # Canonical ID: "{country}_{drug_rxcui}_{agency}"
    drug_rxcui: str  # Links to DrugMolecule
    country: str  # "India", "USA", "UK", etc.
    regulatory_agency: str  # "CDSCO", "FDA", "EMA", "MHRA"
    status: str  # "approved", "withdrawn", "restricted", "under_review"
    approval_date: Optional[str] = None  # ISO format
    approved_indications: Optional[List[str]] = None  # What it's approved FOR
    restricted_indications: Optional[List[str]] = None  # What it's NOT approved for
    special_warnings: Optional[List[str]] = None  # Black box warnings, etc.
    formulations_approved: Optional[List[str]] = None  # tablet, injection, etc.
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        """Canonical ID: country_rxcui_agency."""
        return self.approval_id
    
    def get_entity_type(self) -> str:
        return "Approval"
    
    @staticmethod
    def generate_id(country: str, drug_rxcui: str, agency: str) -> str:
        """Generate canonical approval ID."""
        country_clean = country.lower().replace(" ", "_")
        agency_clean = agency.lower().replace(" ", "_")
        return f"{country_clean}_{drug_rxcui}_{agency_clean}"
    
    def is_approved(self) -> bool:
        """Check if drug is currently approved."""
        return self.status.lower() == "approved"
    
    def is_restricted(self) -> bool:
        """Check if drug has restrictions."""
        return bool(self.restricted_indications) or self.status.lower() == "restricted"
    
    def has_black_box_warning(self) -> bool:
        """Check if drug has serious warnings."""
        if not self.special_warnings:
            return False
        return any("black box" in w.lower() for w in self.special_warnings)


@dataclass
class BillingCode(BaseEntity):
    """
    Represents a billing/reimbursement code (e.g., ICD-10, CPT, HCPCS).
    
    PHASE 6: Future-proofing for administrative/financial integration.
    This entity is a HOOK - data ingestion not yet implemented.
    """
    code: str  # The actual billing code (e.g., "J0171" for Adrenalin)
    code_system: str  # "ICD-10", "CPT", "HCPCS", "ATC"
    description: str
    billable_unit: Optional[str] = None  # "per dose", "per mg", "per unit"
    reimbursement_amount_inr: Optional[float] = None
    effective_date: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """Generate canonical ID after initialization."""
        object.__setattr__(self, 'billing_code_id', 
                          f"{self.code_system}_{self.code}")
    
    billing_code_id: str = None
    
    def get_canonical_id(self) -> str:
        """Canonical ID: code_system_code."""
        return self.billing_code_id
    
    def get_entity_type(self) -> str:
        return "BillingCode"


@dataclass
class InsurancePlan(BaseEntity):
    """
    Represents an insurance plan or coverage scheme.
    
    PHASE 6: Future-proofing for coverage/reimbursement queries.
    This entity is a HOOK - data ingestion not yet implemented.
    
    Examples:
    - CGHS (Central Government Health Scheme)
    - ECHS (Ex-Servicemen Contributory Health Scheme)
    - Ayushman Bharat PM-JAY
    - Private insurance plans
    """
    plan_id: str  # Canonical ID
    plan_name: str
    plan_type: str  # "government", "private", "employer"
    country: str = "India"
    coverage_tier: Optional[str] = None  # "basic", "comprehensive", "premium"
    formulary_list: Optional[List[str]] = None  # List of covered drug RxCUIs
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        """Canonical ID: plan_id."""
        return self.plan_id
    
    def get_entity_type(self) -> str:
        return "InsurancePlan"
    
    def is_government_scheme(self) -> bool:
        """Check if this is a government insurance scheme."""
        return self.plan_type.lower() == "government"


@dataclass
class PriorAuthorization(BaseEntity):
    """
    Represents prior authorization requirements for a drug.
    
    PHASE 6: Future-proofing for administrative workflow integration.
    This entity is a HOOK - data ingestion not yet implemented.
    """
    auth_id: str  # Canonical ID
    drug_rxcui: str  # Link to DrugMolecule
    insurance_plan_id: str  # Link to InsurancePlan
    required: bool
    criteria: Optional[List[str]] = None  # Authorization criteria
    documentation_required: Optional[List[str]] = None
    turnaround_days: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def get_canonical_id(self) -> str:
        """Canonical ID: auth_id."""
        return self.auth_id
    
    def get_entity_type(self) -> str:
        return "PriorAuthorization"
    
    @staticmethod
    def generate_id(drug_rxcui: str, insurance_plan_id: str) -> str:
        """Generate canonical prior auth ID."""
        return f"pa_{drug_rxcui}_{insurance_plan_id}"


# Registry of all entity types
ENTITY_TYPES = {
    "DrugMolecule": DrugMolecule,
    "Drug": Drug,
    "ActiveIngredient": ActiveIngredient,
    "SaltForm": SaltForm,
    "Brand": Brand,
    "Manufacturer": Manufacturer,
    "BiologicalTarget": BiologicalTarget,
    "Pathway": Pathway,
    "Condition": Condition,
    "ClinicalTrial": ClinicalTrial,
    "TrialOutcome": TrialOutcome,  # Phase 3
    "Guideline": Guideline,  # Phase 4
    "GuidelineRecommendation": GuidelineRecommendation,  # Phase 4
    "IndiaContext": IndiaContext,  # Phase 4
    "Approval": Approval,  # Phase 5
    "RegulatoryApproval": RegulatoryApproval,
    "EvidenceStatement": EvidenceStatement,
    "MOAFact": MOAFact,  # Phase 2
    "BillingCode": BillingCode,  # Phase 6 (future-proofing)
    "InsurancePlan": InsurancePlan,  # Phase 6 (future-proofing)
    "PriorAuthorization": PriorAuthorization,  # Phase 6 (future-proofing)
}
