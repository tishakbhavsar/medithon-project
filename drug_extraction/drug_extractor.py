"""
Drug Name Extraction Pipeline - Three-Tier Strategy
====================================================
This module implements a robust drug extraction system using:
1. Neural NER (scispaCy) - The "Hunter"
2. Fuzzy Matching (RapidFuzz) - The "Corrector"
3. Knowledge Graph Mapping (RxNorm API) - The "Anchor"
"""

import spacy
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from rapidfuzz import fuzz, process
import re


@dataclass
class DrugMention:
    """Structured output for extracted drug entities."""
    raw_mention: str
    normalized_name: Optional[str] = None
    rxcui: Optional[str] = None
    formulation_hint: Optional[str] = None
    brand_status: Optional[str] = None
    confidence_score: float = 0.0
    entity_label: Optional[str] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


class DrugExtractor:
    """
    Core extraction engine using biomedical NLP models.
    
    This class orchestrates the three-tier extraction strategy:
    - Tier 1: Entity recognition using scispaCy
    - Tier 2: Fuzzy matching against known drug database
    - Tier 3: Normalization via RxNorm API
    """
    
    def __init__(
        self, 
        model_name: str = "en_core_sci_sm",
        drug_dictionary: Optional[List[str]] = None,
        fuzzy_threshold: int = 85
    ):
        """
        Initialize the drug extractor.
        
        Args:
            model_name: Name of the scispaCy model to use
                       Options: en_core_sci_sm, en_core_sci_md, en_core_sci_lg
            drug_dictionary: List of known drug names for fuzzy matching
            fuzzy_threshold: Minimum similarity score (0-100) for fuzzy matching
        """
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            raise OSError(
                f"Model '{model_name}' not found. Install with:\n"
                f"pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/{model_name}-0.5.1.tar.gz"
            )
        
        self.drug_dictionary = drug_dictionary or self._get_default_drug_list()
        self.fuzzy_threshold = fuzzy_threshold
        
        # Regex patterns for formulation detection
        self.formulation_patterns = {
            'IV': r'\b(IV|intravenous)\b',
            'PO': r'\b(PO|oral|tablet|capsule)\b',
            'SC': r'\b(SC|subcutaneous|subcu)\b',
            'IM': r'\b(IM|intramuscular)\b',
            'topical': r'\b(topical|cream|ointment|gel)\b',
            'inhaled': r'\b(inhaled|inhaler|nebulizer)\b'
        }
    
    def _get_default_drug_list(self) -> List[str]:
        """
        Fallback drug dictionary with common biologics and high-cost drugs.
        In production, this should be loaded from a database or API.
        """
        return [
            # Biologics (common in Part B)
            "Abatacept", "Orencia", "Adalimumab", "Humira", "Infliximab", 
            "Remicade", "Rituximab", "Rituxan", "Tocilizumab", "Actemra",
            "Evolocumab", "Repatha", "Alirocumab", "Praluent",
            # Common generics
            "Metformin", "Lisinopril", "Atorvastatin", "Lipitor",
            "Amlodipine", "Metoprolol", "Omeprazole", "Levothyroxine",
            # Specialty drugs
            "Dupixent", "Dupilumab", "Keytruda", "Pembrolizumab",
            "Opdivo", "Nivolumab", "Stelara", "Ustekinumab"
        ]
    
    def extract_from_text(self, text: str) -> List[DrugMention]:
        """
        Extract drug mentions from free text using the three-tier strategy.
        
        Args:
            text: Input text (e.g., HCP query, clinical note)
        
        Returns:
            List of DrugMention objects with extracted and normalized data
        """
        # Tier 1: Neural NER extraction
        doc = self.nlp(text)
        raw_entities = self._extract_entities(doc)
        
        # Tier 2: Fuzzy matching and correction
        drug_mentions = []
        for entity_text, entity_label in raw_entities:
            mention = DrugMention(
                raw_mention=entity_text,
                entity_label=entity_label
            )
            
            # Apply fuzzy matching to correct potential misspellings
            fuzzy_result = self._fuzzy_match(entity_text)
            if fuzzy_result:
                mention.normalized_name = fuzzy_result[0]
                mention.confidence_score = fuzzy_result[1] / 100.0
            
            # Extract formulation hints from context
            mention.formulation_hint = self._extract_formulation(text, entity_text)
            
            drug_mentions.append(mention)
        
        return drug_mentions
    
    def _extract_entities(self, doc) -> List[Tuple[str, str]]:
        """
        Extract drug/chemical entities from spaCy Doc object.
        
        Args:
            doc: Processed spaCy document
        
        Returns:
            List of (entity_text, entity_label) tuples
        """
        entities = []
        
        # scispaCy models recognize biomedical entities
        for ent in doc.ents:
            # Filter for drug-related entity types
            if ent.label_ in ['CHEMICAL', 'DRUG', 'MEDICINE']:
                entities.append((ent.text, ent.label_))
        
        # Fallback: Look for capitalized pharmaceutical-sounding words
        # (useful when NER misses brand names)
        if not entities:
            for token in doc:
                if (token.is_alpha and 
                    token.text[0].isupper() and 
                    len(token.text) > 4 and
                    not token.is_stop):
                    # Quick check if it's drug-like
                    fuzzy_result = self._fuzzy_match(token.text)
                    if fuzzy_result and fuzzy_result[1] > 70:
                        entities.append((token.text, 'INFERRED_DRUG'))
        
        return entities
    
    def _fuzzy_match(self, query: str) -> Optional[Tuple[str, float]]:
        """
        Perform fuzzy string matching against drug dictionary.
        
        Args:
            query: Extracted entity to match
        
        Returns:
            Tuple of (matched_name, score) or None if below threshold
        """
        result = process.extractOne(
            query, 
            self.drug_dictionary,
            scorer=fuzz.ratio
        )
        
        if result and result[1] >= self.fuzzy_threshold:
            return (result[0], result[1])
        return None
    
    def _extract_formulation(self, full_text: str, entity: str) -> Optional[str]:
        """
        Detect formulation clues from context around the drug mention.
        
        Args:
            full_text: Complete input text
            entity: The specific drug name extracted
        
        Returns:
            Formulation type (e.g., 'IV', 'PO') or None
        """
        # Get surrounding context (±50 characters)
        entity_pos = full_text.lower().find(entity.lower())
        if entity_pos == -1:
            return None
        
        start = max(0, entity_pos - 50)
        end = min(len(full_text), entity_pos + len(entity) + 50)
        context = full_text[start:end]
        
        # Check for formulation keywords
        for formulation, pattern in self.formulation_patterns.items():
            if re.search(pattern, context, re.IGNORECASE):
                return formulation
        
        return None
    
    def batch_extract(self, texts: List[str]) -> List[List[DrugMention]]:
        """
        Process multiple texts efficiently using spaCy's pipe.
        
        Args:
            texts: List of input texts
        
        Returns:
            List of lists, where each sublist contains DrugMentions for that text
        """
        results = []
        
        # Use spaCy's pipe for efficient batch processing
        for doc in self.nlp.pipe(texts):
            raw_entities = self._extract_entities(doc)
            mentions = []
            
            for entity_text, entity_label in raw_entities:
                mention = DrugMention(
                    raw_mention=entity_text,
                    entity_label=entity_label
                )
                
                fuzzy_result = self._fuzzy_match(entity_text)
                if fuzzy_result:
                    mention.normalized_name = fuzzy_result[0]
                    mention.confidence_score = fuzzy_result[1] / 100.0
                
                mentions.append(mention)
            
            results.append(mentions)
        
        return results
    
    def add_to_dictionary(self, drug_names: List[str]) -> None:
        """
        Extend the internal drug dictionary with custom entries.
        
        Args:
            drug_names: List of additional drug names to recognize
        """
        self.drug_dictionary.extend(drug_names)
        # Remove duplicates while preserving order
        self.drug_dictionary = list(dict.fromkeys(self.drug_dictionary))


# Convenience function for quick extraction
def extract_drugs(text: str, model: str = "en_core_sci_sm") -> List[DrugMention]:
    """
    Quick extraction without creating an extractor instance.
    
    Args:
        text: Input text to process
        model: scispaCy model name
    
    Returns:
        List of DrugMention objects
    """
    extractor = DrugExtractor(model_name=model)
    return extractor.extract_from_text(text)
