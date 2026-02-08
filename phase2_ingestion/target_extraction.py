"""
Phase 2 Part 3: MOA Text → Target Extraction

Extracts structured pharmacological information from MOA text:
- Biological targets (receptors, enzymes, proteins)
- Interaction types (agonist, antagonist, inhibitor)
- Confidence scores

Architecture: Strategy pattern with pluggable extractors
- RegexTargetExtractor (baseline, 80% coverage)
- Future: BioBERTExtractor, GPTExtractor
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, Tuple
import re


@dataclass
class TargetExtraction:
    """
    Result of target extraction from MOA text.
    
    Attributes:
        target_name: Human-readable target name (e.g., "beta-1 adrenergic receptor")
        target_id: Ontology ID if mappable (e.g., UniProt, ChEBI)
        interaction_type: Type of interaction (agonist, antagonist, inhibitor, etc.)
        confidence: Confidence score 0.0-1.0
        evidence_text: Text snippet supporting extraction
    """
    target_name: str
    target_id: Optional[str]
    interaction_type: str
    confidence: float
    evidence_text: str


class TargetExtractor(ABC):
    """
    Abstract base class for target extraction strategies.
    
    Implementations must be stateless and thread-safe.
    """
    
    @abstractmethod
    def extract(self, moa_text: str) -> List[TargetExtraction]:
        """
        Extract targets and interactions from MOA text.
        
        Args:
            moa_text: Raw MOA text from regulatory/literature sources
            
        Returns:
            List of TargetExtraction objects (may be empty)
        """
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Name of this extraction strategy."""
        pass


class RegexTargetExtractor(TargetExtractor):
    """
    Regex-based target extractor for common drug classes.
    
    Covers ~80% of therapeutic agents through pattern matching.
    Fast, deterministic, no external dependencies.
    
    Confidence Scoring:
    - 0.90: Exact match with specific subtype (e.g., "beta-1 receptor")
    - 0.75: General class match (e.g., "beta receptor")
    - 0.60: Weak match (general enzyme class)
    """
    
    # Interaction type patterns (capture groups: type, target)
    INTERACTION_PATTERNS = [
        # Beta blockers (most specific first)
        (r'(beta[\s-]?1[\s-]?selective|β1[\s-]?selective).*?(adrenergic\s+receptor|adrenoceptor).*?(block|antagonis)', 
         'beta-1 adrenergic receptor', 'antagonist', 0.90),
        
        (r'(beta|β).*?(adrenergic\s+receptor|adrenoceptor).*?(block|antagonis)',
         'beta adrenergic receptor', 'antagonist', 0.75),
        
        # ACE inhibitors
        (r'inhibit.*?(angiotensin[- ]converting[- ]enzyme|ACE\b)',
         'angiotensin-converting enzyme', 'inhibitor', 0.90),
        
        # ARBs (Angiotensin Receptor Blockers)
        (r'(angiotensin\s+II|AT1).*?receptor.*?(block|antagonis)',
         'angiotensin II type 1 receptor', 'antagonist', 0.90),
        
        # Calcium channel blockers
        (r'(calcium|Ca2\+).*?channel.*?(block|antagonis)',
         'calcium channel', 'antagonist', 0.85),
        
        # COX inhibitors
        (r'inhibit.*?(cyclooxygenase[- ]?2|COX[- ]?2)',
         'cyclooxygenase-2', 'inhibitor', 0.90),
        
        (r'inhibit.*?(cyclooxygenase|COX)',
         'cyclooxygenase', 'inhibitor', 0.80),
        
        # SSRIs
        (r'(selective\s+)?serotonin.*?reuptake.*?inhibit',
         'serotonin transporter', 'inhibitor', 0.85),
        
        # Dopamine agonists
        (r'dopamine.*?(receptor|D[1-5]).*?(agonist|activat)',
         'dopamine receptor', 'agonist', 0.80),
        
        # GABA agonists
        (r'GABA.*?(receptor|agonist)',
         'GABA receptor', 'agonist', 0.80),
        
        # Opioid agonists/antagonists
        (r'(mu|μ|kappa|κ|delta|δ).*?opioid.*?receptor.*?(agonist|partial\s+agonist)',
         'opioid receptor', 'agonist', 0.85),
        
        (r'opioid.*?receptor.*?(antagonist|block)',
         'opioid receptor', 'antagonist', 0.85),
        
        # H1 antagonists (antihistamines)
        (r'histamine.*?(H1|H-1).*?(receptor).*?(antagonist|block)',
         'histamine H1 receptor', 'antagonist', 0.90),
        
        # Proton pump inhibitors
        (r'inhibit.*?(proton\s+pump|H\+/K\+[\s-]?ATPase)',
         'H+/K+ ATPase', 'inhibitor', 0.90),
        
        # Statins (HMG-CoA reductase inhibitors)
        (r'inhibit.*?(HMG[\s-]?CoA\s+reductase|3-hydroxy-3-methylglutaryl)',
         'HMG-CoA reductase', 'inhibitor', 0.90),
        
        # Alpha blockers
        (r'(alpha|α).*?(adrenergic\s+receptor|adrenoceptor).*?(block|antagonis)',
         'alpha adrenergic receptor', 'antagonist', 0.80),
        
        # Sodium channel blockers
        (r'sodium.*?channel.*?(block|inhibit)',
         'sodium channel', 'antagonist', 0.80),
        
        # Benzodiazepines (GABA-A positive modulators)
        (r'GABA[- ]?A.*?(modulator|potentiat|enhance)',
         'GABA-A receptor', 'positive_modulator', 0.80),
    ]
    
    def __init__(self):
        """Initialize compiled regex patterns."""
        self.compiled_patterns = [
            (re.compile(pattern, re.IGNORECASE), target, interaction, conf)
            for pattern, target, interaction, conf in self.INTERACTION_PATTERNS
        ]
    
    @property
    def name(self) -> str:
        return "regex_pattern_matcher"
    
    def extract(self, moa_text: str) -> List[TargetExtraction]:
        """
        Extract targets using regex patterns.
        
        Strategy:
        1. Try all patterns (most specific first)
        2. Return highest confidence match per target
        3. Deduplicate by target_name
        
        Args:
            moa_text: MOA text to analyze
            
        Returns:
            List of TargetExtraction objects
        """
        if not moa_text:
            return []
        
        extractions = []
        seen_targets = set()
        
        # Try each pattern
        for pattern, target_name, interaction_type, confidence in self.compiled_patterns:
            match = pattern.search(moa_text)
            
            if match:
                # Skip if we already found this target with higher confidence
                if target_name in seen_targets:
                    continue
                
                # Extract evidence text (context around match)
                start = max(0, match.start() - 50)
                end = min(len(moa_text), match.end() + 50)
                evidence = moa_text[start:end].strip()
                
                extraction = TargetExtraction(
                    target_name=target_name,
                    target_id=None,  # Phase 2.2: Map to ontology IDs
                    interaction_type=interaction_type,
                    confidence=confidence,
                    evidence_text=evidence
                )
                
                extractions.append(extraction)
                seen_targets.add(target_name)
        
        # Sort by confidence (highest first)
        extractions.sort(key=lambda x: x.confidence, reverse=True)
        
        return extractions


# Confidence threshold for storing extraction results
MIN_EXTRACTION_CONFIDENCE = 0.75  # Only store if regex confidence >= 75%


def get_target_extractor(strategy: str = "regex") -> TargetExtractor:
    """
    Factory function for target extractors.
    
    Args:
        strategy: Extraction strategy ("regex", "biobert", "gpt4")
        
    Returns:
        TargetExtractor instance
    """
    if strategy == "regex":
        return RegexTargetExtractor()
    elif strategy == "biobert":
        raise NotImplementedError("BioBERT extractor not yet implemented")
    elif strategy == "gpt4":
        raise NotImplementedError("GPT-4 extractor not yet implemented")
    else:
        raise ValueError(f"Unknown extraction strategy: {strategy}")
