"""
Phase 2 — Pharmacology Ingestion Service
=========================================

Orchestrates MOA data retrieval from multiple sources with fallback logic.

Priority Order:
1. openFDA (structured, regulatory)
2. DailyMed (complete XML, regulatory)
3. PubMed (literature, fallback only)

This is THE CORE of Phase 2 ingestion.
"""

from typing import List, Optional, Tuple
from dataclasses import dataclass

from ontology import DrugMolecule, BiologicalTarget, Pathway, MOAFact
from .target_extraction import get_target_extractor, MIN_EXTRACTION_CONFIDENCE
from .pathway_extraction import get_pathway_extractor, MIN_PATHWAY_CONFIDENCE
from .data_quality import merge_moa_facts, deduplicate_moa_facts, detect_conflicts
from .openfda_client import OpenFDAClient, get_openfda_client
from .dailymed_client import DailyMedClient, get_dailymed_client
from .pubmed_client import PubMedClient, get_pubmed_client


@dataclass
class IngestionResult:
    """
    Result of MOA ingestion for one DrugMolecule.
    
    Contains:
    - All MOAFact entities created
    - Success/failure status
    - Source metadata
    """
    drug_rxcui: str
    drug_inn: str
    
    moa_facts: List[MOAFact]
    
    # Source tracking
    openfda_attempted: bool = False
    openfda_success: bool = False
    dailymed_attempted: bool = False
    dailymed_success: bool = False
    pubmed_attempted: bool = False
    pubmed_success: bool = False
    
    errors: List[str] = None
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.warnings is None:
            self.warnings = []
    
    def has_moa(self) -> bool:
        """Check if any MOA facts were created."""
        return len(self.moa_facts) > 0
    
    def get_highest_confidence(self) -> float:
        """Get highest confidence score among all MOA facts."""
        if not self.moa_facts:
            return 0.0
        return max(fact.confidence for fact in self.moa_facts)
    
    def get_source_summary(self) -> str:
        """Get human-readable source summary."""
        sources = []
        if self.openfda_success:
            sources.append("openFDA")
        if self.dailymed_success:
            sources.append("DailyMed")
        if self.pubmed_success:
            sources.append("PubMed")
        
        if sources:
            return ", ".join(sources)
        return "No sources"


class PharmacologyIngestionService:
    """
    Orchestrates MOA data ingestion from multiple sources.
    
    Implements explicit fallback logic:
    1. Try openFDA first (structured, high confidence)
    2. If MOA found → STOP
    3. Try DailyMed (complete XML)
    4. If richer MOA found → MERGE or REPLACE
    5. Try PubMed (literature)
    6. Only if both regulatory sources failed or low confidence
    
    This class:
    - Calls clients in priority order
    - Applies fallback logic
    - Creates MOAFact objects
    - Attaches provenance + confidence
    """
    
    # Confidence thresholds
    HIGH_CONFIDENCE_THRESHOLD = 0.7
    MIN_ACCEPTABLE_CONFIDENCE = 0.5
    
    def __init__(
        self,
        openfda_api_key: Optional[str] = None,
        pubmed_api_key: Optional[str] = None,
        pubmed_email: Optional[str] = None
    ):
        """
        Initialize ingestion service.
        
        Args:
            openfda_api_key: openFDA API key (optional)
            pubmed_api_key: NCBI API key (optional)
            pubmed_email: Contact email for NCBI (required by TOS)
        """
        self.openfda = get_openfda_client(api_key=openfda_api_key)
        self.dailymed = get_dailymed_client()
        self.pubmed = get_pubmed_client(api_key=pubmed_api_key, email=pubmed_email)
        
        # Import RxNorm client for ingredient → product expansion
        from phase1_resolution import get_rxnorm_client
        self.rxnorm = get_rxnorm_client()
        
        # Target extractor (Phase 2 Part 3)
        self.target_extractor = get_target_extractor(strategy="regex")
        
        # Pathway extractor (Phase 2 Part 6)
        self.pathway_extractor = get_pathway_extractor()
    
    def ingest_moa(self, drug: DrugMolecule) -> IngestionResult:
        """
        PRIMARY METHOD: Ingest MOA for a DrugMolecule.
        
        Implements the complete fallback logic.
        
        Args:
            drug: DrugMolecule entity (must have rxcui and inn_name)
            
        Returns:
            IngestionResult with MOAFact entities and metadata
        """
        result = IngestionResult(
            drug_rxcui=drug.rxcui,
            drug_inn=drug.inn_name,
            moa_facts=[]
        )
        
        # STEP 1: Try openFDA (primary source)
        openfda_facts = self._try_openfda(drug, result)
        
        if openfda_facts:
            result.moa_facts.extend(openfda_facts)
            
            # Check if we have high-confidence MOA
            max_confidence = max(f.confidence for f in openfda_facts)
            if max_confidence >= self.HIGH_CONFIDENCE_THRESHOLD:
                # High confidence → STOP, don't try other sources
                return result
        
        # STEP 2: Try DailyMed (fallback for completeness)
        dailymed_facts = self._try_dailymed(drug, result)
        
        if dailymed_facts:
            # Merge or replace based on confidence
            result.moa_facts = self._merge_moa_facts(
                result.moa_facts,
                dailymed_facts
            )
            
            # Check confidence again
            max_confidence = max(f.confidence for f in result.moa_facts)
            if max_confidence >= self.HIGH_CONFIDENCE_THRESHOLD:
                return result
        
        # STEP 3: Try PubMed (last resort, literature only)
        # Only attempt if:
        # - Both regulatory sources failed, OR
        # - Confidence is too low
        should_try_pubmed = (
            not result.openfda_success and not result.dailymed_success
        ) or (
            result.has_moa() and result.get_highest_confidence() < self.MIN_ACCEPTABLE_CONFIDENCE
        )
        
        if should_try_pubmed:
            pubmed_facts = self._try_pubmed(drug, result)
            if pubmed_facts:
                result.moa_facts = self._merge_moa_facts(
                    result.moa_facts,
                    pubmed_facts
                )
        
        return result
    
    def _try_openfda(self, drug: DrugMolecule, result: IngestionResult) -> List[MOAFact]:
        """
        Try to get MOA from openFDA.
        
        PHASE 2 RULE: Never use ingredient-level RxCUI directly.
        Must expand to product RxCUIs first.
        
        Args:
            drug: DrugMolecule
            result: IngestionResult to update
            
        Returns:
            List of MOAFact objects
        """
        result.openfda_attempted = True
        
        try:
            # STEP 1: Expand ingredient RxCUI → product RxCUIs
            product_rxcuis = self.rxnorm.get_product_rxcuis(drug.rxcui)
            
            if not product_rxcuis:
                result.warnings.append(
                    f"No product RxCUIs found for ingredient RxCUI {drug.rxcui}, "
                    f"falling back to generic name search"
                )
                # Fallback: Use generic name search
                labels = self.openfda.fetch_labels_by_generic_name(drug.inn_name)
                search_type = "generic_name"
            else:
                # STEP 2: Query openFDA with product RxCUIs
                labels = self.openfda.fetch_labels_by_product_rxcuis(product_rxcuis)
                search_type = "product_rxcui"
            
            if not labels:
                result.warnings.append(
                    f"No openFDA labels found for {drug.inn_name} "
                    f"(tried {len(product_rxcuis) if product_rxcuis else 0} product RxCUIs + name search)"
                )
                return []
            
            # Extract MOA facts from labels
            moa_facts = []
            for label in labels:
                if not label.has_moa():
                    continue
                
                # Create MOAFact
                moa_text = label.get_moa_text()
                
                # Adjust confidence based on search method
                if search_type == "product_rxcui":
                    confidence = 0.85  # High: product-level match
                    extraction_method = "structured_field"
                else:  # generic_name
                    confidence = 0.75  # Slightly lower: name-based match
                    extraction_method = "structured_field_name_search"
                
                # Phase 2 Part 3: Extract targets from MOA text
                target_id = None
                interaction_type = "unspecified"
                
                target_extractions = self.target_extractor.extract(moa_text)
                if target_extractions:
                    # Use highest confidence extraction
                    best_extraction = target_extractions[0]
                    
                    # Only populate if confidence meets threshold
                    if best_extraction.confidence >= MIN_EXTRACTION_CONFIDENCE:
                        # For now, use target_name as ID (Phase 2.2 will map to ontology)
                        target_id = best_extraction.target_name
                        interaction_type = best_extraction.interaction_type
                
                # Phase 2 Part 6: Extract pathways from MOA text
                pathway_id = None
                
                pathway_extractions = self.pathway_extractor.extract(moa_text)
                if pathway_extractions:
                    best_pathway = pathway_extractions[0]
                    
                    if best_pathway.confidence >= MIN_PATHWAY_CONFIDENCE:
                        pathway_id = best_pathway.pathway_name
                
                fact = MOAFact(
                    moa_fact_id=MOAFact.generate_id(
                        drug_rxcui=drug.rxcui,
                        target_id=target_id,
                        interaction_type=interaction_type,
                        source_id=f"openFDA:{label.set_id}"
                    ),
                    drug_rxcui=drug.rxcui,  # Always attach to ingredient-level molecule
                    target_id=target_id,
                    pathway_id=pathway_id,
                    interaction_type=interaction_type,
                    source="openFDA",
                    source_id=label.set_id,
                    source_date=label.effective_time,
                    confidence=confidence,
                    extraction_method=extraction_method,
                    raw_moa_text=moa_text
                )
                
                moa_facts.append(fact)
            
            if moa_facts:
                result.openfda_success = True
            
            return moa_facts
            
        except Exception as e:
            result.errors.append(f"openFDA error: {str(e)}")
            return []
    
    def _try_dailymed(self, drug: DrugMolecule, result: IngestionResult) -> List[MOAFact]:
        """
        Try to get MOA from DailyMed.
        
        Args:
            drug: DrugMolecule
            result: IngestionResult to update
            
        Returns:
            List of MOAFact objects
        """
        result.dailymed_attempted = True
        
        try:
            # Fetch SPLs by RxCUI with name fallback
            spls = self.dailymed.fetch_spl(drug.rxcui, drug_name=drug.inn_name)
            
            if not spls:
                result.warnings.append(f"No DailyMed SPLs found for RxCUI {drug.rxcui} or name '{drug.inn_name}'")
                return []
            
            # Extract MOA facts
            moa_facts = []
            for spl in spls:
                # Phase 2.0: DailyMed JSON doesn't include MOA text
                # Need to fetch full XML for complete data
                # For now, try to fetch XML
                xml_content = self.dailymed.fetch_spl_xml(spl.set_id)
                
                if not xml_content:
                    continue
                
                moa_text = self.dailymed.parse_moa_from_xml(xml_content)
                
                if not moa_text:
                    continue
                
                # Phase 2 Part 3: Extract targets from MOA text
                target_id = None
                interaction_type = "unspecified"
                
                target_extractions = self.target_extractor.extract(moa_text)
                if target_extractions:
                    best_extraction = target_extractions[0]
                    
                    if best_extraction.confidence >= MIN_EXTRACTION_CONFIDENCE:
                        target_id = best_extraction.target_name
                        interaction_type = best_extraction.interaction_type
                
                # Phase 2 Part 6: Extract pathways from MOA text
                pathway_id = None
                
                pathway_extractions = self.pathway_extractor.extract(moa_text)
                if pathway_extractions:
                    best_pathway = pathway_extractions[0]
                    
                    if best_pathway.confidence >= MIN_PATHWAY_CONFIDENCE:
                        pathway_id = best_pathway.pathway_name
                
                # Create MOAFact
                fact = MOAFact(
                    moa_fact_id=MOAFact.generate_id(
                        drug_rxcui=drug.rxcui,
                        target_id=target_id,
                        interaction_type=interaction_type,
                        source_id=f"DailyMed:{spl.set_id}"
                    ),
                    drug_rxcui=drug.rxcui,
                    target_id=target_id,
                    pathway_id=pathway_id,
                    interaction_type=interaction_type,
                    source="DailyMed",
                    source_id=spl.set_id,
                    source_date=spl.effective_time,
                    confidence=0.80,  # DailyMed is regulatory, slightly lower than openFDA
                    extraction_method="xml_parsing",
                    raw_moa_text=moa_text
                )
                
                moa_facts.append(fact)
            
            if moa_facts:
                result.dailymed_success = True
            
            return moa_facts
            
        except Exception as e:
            result.errors.append(f"DailyMed error: {str(e)}")
            return []
    
    def _try_pubmed(self, drug: DrugMolecule, result: IngestionResult) -> List[MOAFact]:
        """
        Try to get MOA from PubMed literature.
        
        Args:
            drug: DrugMolecule
            result: IngestionResult to update
            
        Returns:
            List of MOAFact objects
        """
        result.pubmed_attempted = True
        
        try:
            # Search PubMed
            abstracts = self.pubmed.search_moa(drug.inn_name, max_results=5)
            
            if not abstracts:
                result.warnings.append(f"No PubMed abstracts found for {drug.inn_name}")
                return []
            
            # Extract MOA facts
            moa_facts = []
            for abstract in abstracts:
                if not abstract.has_abstract():
                    continue
                
                # Combine title and abstract
                moa_text = f"{abstract.title}\n\n{abstract.abstract}"
                
                # Phase 2 Part 3: Extract targets from MOA text
                target_id = None
                interaction_type = "unspecified"
                
                target_extractions = self.target_extractor.extract(moa_text)
                if target_extractions:
                    best_extraction = target_extractions[0]
                    
                    if best_extraction.confidence >= MIN_EXTRACTION_CONFIDENCE:
                        target_id = best_extraction.target_name
                        interaction_type = best_extraction.interaction_type
                
                # Phase 2 Part 6: Extract pathways from MOA text
                pathway_id = None
                
                pathway_extractions = self.pathway_extractor.extract(moa_text)
                if pathway_extractions:
                    best_pathway = pathway_extractions[0]
                    
                    if best_pathway.confidence >= MIN_PATHWAY_CONFIDENCE:
                        pathway_id = best_pathway.pathway_name
                
                # Create MOAFact
                fact = MOAFact(
                    moa_fact_id=MOAFact.generate_id(
                        drug_rxcui=drug.rxcui,
                        target_id=target_id,
                        interaction_type=interaction_type,
                        source_id=f"PubMed:{abstract.pmid}"
                    ),
                    drug_rxcui=drug.rxcui,
                    target_id=target_id,
                    pathway_id=pathway_id,
                    interaction_type=interaction_type,
                    source="PubMed",
                    source_id=abstract.pmid,
                    source_date=abstract.pub_year,
                    confidence=0.60 if abstract.is_review() else 0.50,  # Lower confidence for literature
                    extraction_method="literature_abstract",
                    raw_moa_text=moa_text
                )
                
                moa_facts.append(fact)
            
            if moa_facts:
                result.pubmed_success = True
            
            return moa_facts
            
        except Exception as e:
            result.errors.append(f"PubMed error: {str(e)}")
            return []
    
    def _merge_moa_facts(
        self,
        existing_facts: List[MOAFact],
        new_facts: List[MOAFact]
    ) -> List[MOAFact]:
        """
        Merge new MOA facts with existing ones.
        
        Phase 2 Part 4: Uses data quality module for:
        - Deduplication based on content similarity
        - Quality scoring (source authority + confidence)
        - Keeping all high-quality regulatory sources
        
        Args:
            existing_facts: Facts already collected
            new_facts: New facts to merge
            
        Returns:
            Merged and deduplicated list of MOAFact objects
        """
        # Use data quality module for intelligent merging
        return merge_moa_facts(
            existing_facts,
            new_facts,
            deduplicate=True  # Always deduplicate during ingestion
        )


# Global singleton instance
        return all_facts


# Singleton pattern
_service: Optional[PharmacologyIngestionService] = None

def get_ingestion_service(
    openfda_api_key: Optional[str] = None,
    pubmed_api_key: Optional[str] = None,
    pubmed_email: Optional[str] = None
) -> PharmacologyIngestionService:
    """Get singleton ingestion service instance."""
    global _service
    if _service is None:
        _service = PharmacologyIngestionService(
            openfda_api_key=openfda_api_key,
            pubmed_api_key=pubmed_api_key,
            pubmed_email=pubmed_email
        )
    return _service
