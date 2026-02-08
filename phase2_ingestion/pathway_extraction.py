"""
Phase 2 Part 6: Pathway Extraction

Extracts biological pathways mentioned in MOA text.
Uses regex patterns to identify common pathways.

Note: This is a baseline implementation. For production, consider:
- Pathway ontologies (Reactome, KEGG, WikiPathways)
- NER models trained on pathway data
- Entity linking to canonical pathway IDs
"""

import re
from typing import List, Optional, Set
from dataclasses import dataclass


@dataclass
class PathwayExtraction:
    """
    Result of pathway extraction from MOA text.
    
    Attributes:
        pathway_name: Human-readable pathway name
        pathway_id: Ontology ID if mappable (e.g., Reactome, KEGG)
        confidence: Confidence score 0.0-1.0
        evidence_text: Text snippet supporting extraction
    """
    pathway_name: str
    pathway_id: Optional[str]
    confidence: float
    evidence_text: str


class PathwayExtractor:
    """
    Regex-based pathway extractor for common biological pathways.
    
    Covers major pharmacological pathways:
    - RAAS (Renin-Angiotensin-Aldosterone System)
    - Adrenergic signaling
    - Prostaglandin synthesis
    - Serotonin/dopamine signaling
    - Lipid metabolism
    """
    
    # Pathway patterns: (regex, pathway_name, confidence)
    PATHWAY_PATTERNS = [
        # Cardiovascular pathways
        (r'renin[\s-]angiotensin[\s-]aldosterone|RAAS',
         'renin-angiotensin-aldosterone system',
         0.90),
        
        (r'angiotensin\s+(I{1,2}|1|2)',
         'renin-angiotensin system',
         0.85),
        
        (r'adrenergic\s+(signal|pathway|system)',
         'adrenergic signaling pathway',
         0.85),
        
        (r'sympathetic\s+(nervous\s+system|pathway)',
         'sympathetic nervous system',
         0.85),
        
        # Inflammatory pathways
        (r'prostaglandin\s+(synthesis|pathway|production)',
         'prostaglandin synthesis pathway',
         0.90),
        
        (r'arachidonic\s+acid\s+(cascade|pathway)',
         'arachidonic acid metabolic pathway',
         0.90),
        
        (r'cyclooxygenase\s+pathway',
         'prostaglandin biosynthesis',
         0.85),
        
        # Neurotransmitter pathways
        (r'serotonin\s+(pathway|signaling|system)',
         'serotonin signaling pathway',
         0.85),
        
        (r'dopamine\s+(pathway|signaling|system)',
         'dopamine signaling pathway',
         0.85),
        
        (r'GABA[\s-]?ergic\s+(pathway|signaling)',
         'GABAergic synapse',
         0.85),
        
        (r'cholinergic\s+(pathway|signaling)',
         'cholinergic synapse',
         0.85),
        
        # Metabolic pathways
        (r'cholesterol\s+(synthesis|biosynthesis|pathway)',
         'cholesterol biosynthesis',
         0.90),
        
        (r'mevalonate\s+pathway',
         'cholesterol biosynthesis via mevalonate',
         0.90),
        
        (r'fatty\s+acid\s+(synthesis|metabolism)',
         'fatty acid metabolic pathway',
         0.80),
        
        # Cell signaling
        (r'cAMP[\s-]dependent\s+pathway',
         'cAMP-mediated signaling',
         0.85),
        
        (r'calcium\s+signaling',
         'calcium signaling pathway',
         0.80),
        
        (r'G[\s-]?protein[\s-]coupled\s+receptor',
         'GPCR signaling pathway',
         0.75),
        
        # Coagulation
        (r'coagulation\s+(cascade|pathway)',
         'blood coagulation cascade',
         0.90),
        
        (r'thrombin\s+pathway',
         'coagulation pathway',
         0.85),
    ]
    
    def __init__(self):
        """Initialize compiled regex patterns."""
        self.compiled_patterns = [
            (re.compile(pattern, re.IGNORECASE), pathway, conf)
            for pattern, pathway, conf in self.PATHWAY_PATTERNS
        ]
    
    def extract(self, moa_text: str) -> List[PathwayExtraction]:
        """
        Extract pathways from MOA text.
        
        Args:
            moa_text: MOA text to analyze
            
        Returns:
            List of PathwayExtraction objects
        """
        if not moa_text:
            return []
        
        extractions = []
        seen_pathways = set()
        
        # Try each pattern
        for pattern, pathway_name, confidence in self.compiled_patterns:
            match = pattern.search(moa_text)
            
            if match and pathway_name not in seen_pathways:
                # Extract evidence text
                start = max(0, match.start() - 50)
                end = min(len(moa_text), match.end() + 50)
                evidence = moa_text[start:end].strip()
                
                extraction = PathwayExtraction(
                    pathway_name=pathway_name,
                    pathway_id=None,  # Future: Map to Reactome/KEGG IDs
                    confidence=confidence,
                    evidence_text=evidence
                )
                
                extractions.append(extraction)
                seen_pathways.add(pathway_name)
        
        # Sort by confidence
        extractions.sort(key=lambda x: x.confidence, reverse=True)
        
        return extractions


# Confidence threshold for storing pathway extractions
MIN_PATHWAY_CONFIDENCE = 0.80


def get_pathway_extractor() -> PathwayExtractor:
    """Factory function for pathway extractor."""
    return PathwayExtractor()
