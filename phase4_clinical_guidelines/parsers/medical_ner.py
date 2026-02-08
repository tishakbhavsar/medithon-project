"""
Medical Named Entity Recognition
==================================

PHASE 4c: Extract drug mentions from clinical text using NER.

Improves upon pattern-based drug detection with:
- Medical entity recognition
- Brand name → Generic name mapping
- Drug class detection
- Better handling of complex medical text

Uses spaCy with biomedical models when available.
Falls back to enhanced pattern matching.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from typing import List, Dict, Set, Optional
from dataclasses import dataclass
import re


@dataclass
class DrugMention:
    """A drug mention extracted from text."""
    text: str  # Original text ("Metoprolol", "beta-blockers")
    start_pos: int  # Character position in text
    end_pos: int  # End position
    mention_type: str  # "generic", "brand", "class"
    confidence: float  # 0.0 to 1.0
    normalized_name: Optional[str] = None  # INN name if known
    

class MedicalNER:
    """
    Medical Named Entity Recognition for drug extraction.
    
    Phase 4c: Extracts drug mentions from clinical text.
    
    Features:
    - Generic drug name detection
    - Brand name → Generic mapping
    - Drug class detection
    - Enhanced pattern matching
    
    Future enhancement: Use spaCy with en_ner_bc5cdr_md model
    (BC5CDR: BioCreative V Chemical-Disease Relation corpus)
    """
    
    def __init__(self, use_spacy: bool = False):
        """
        Initialize NER.
        
        Args:
            use_spacy: If True, try to use spaCy biomedical model
        """
        self.use_spacy = use_spacy
        self.nlp = None
        
        if use_spacy:
            try:
                import spacy
                # Try to load biomedical model
                # Install with: pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_ner_bc5cdr_md-0.5.1.tar.gz
                self.nlp = spacy.load("en_ner_bc5cdr_md")
            except:
                print("Warning: spaCy biomedical model not available. Using pattern matching.")
                self.use_spacy = False
        
        self._load_drug_databases()
    
    def _load_drug_databases(self) -> None:
        """Load drug name databases."""
        
        # Common generic drug suffixes
        self.generic_suffixes = {
            # Beta-blockers
            "-olol": "beta_blocker",
            # ACE Inhibitors
            "-pril": "ace_inhibitor",
            # ARBs
            "-sartan": "arb",
            # CCBs
            "-dipine": "ccb",
            # Statins
            "-statin": "statin",
            # Biguanides
            "-formin": "biguanide",
            # SGLT2 inhibitors
            "-gliflozin": "sglt2_inhibitor",
            # DPP-4 inhibitors
            "-gliptin": "dpp4_inhibitor",
            # Sulfonylureas
            "-gliride": "sulfonylurea",
            # Thrombolytics
            "-plase": "thrombolytic",
        }
        
        # Brand name → Generic name mapping
        self.brand_to_generic = {
            # Beta-blockers
            "lopressor": "metoprolol",
            "toprol": "metoprolol",
            "tenormin": "atenolol",
            "inderal": "propranolol",
            "coreg": "carvedilol",
            
            # ACE Inhibitors
            "vasotec": "enalapril",
            "prinivil": "lisinopril",
            "zestril": "lisinopril",
            "altace": "ramipril",
            "accupril": "quinapril",
            
            # ARBs
            "cozaar": "losartan",
            "diovan": "valsartan",
            "atacand": "candesartan",
            "avapro": "irbesartan",
            
            # CCBs
            "norvasc": "amlodipine",
            "cardizem": "diltiazem",
            "procardia": "nifedipine",
            
            # Statins
            "lipitor": "atorvastatin",
            "crestor": "rosuvastatin",
            "zocor": "simvastatin",
            "pravachol": "pravastatin",
            
            # Diabetes
            "glucophage": "metformin",
            "januvia": "sitagliptin",
            "jardiance": "empagliflozin",
            "farxiga": "dapagliflozin",
            "trulicity": "dulaglutide",
            "ozempic": "semaglutide",
            
            # Anticoagulants
            "plavix": "clopidogrel",
            "coumadin": "warfarin",
            "xarelto": "rivaroxaban",
            "eliquis": "apixaban",
            
            # Indian brands
            "metolar": "metoprolol",
            "stamlo": "amlodipine",
            "telma": "telmisartan",
            "concor": "bisoprolol",
        }
        
        # Drug class names
        self.drug_classes = {
            # Cardiovascular
            "beta_blocker": ["beta-blocker", "beta blocker", "β-blocker", "beta-adrenergic blocker"],
            "ace_inhibitor": ["ace inhibitor", "ace-inhibitor", "angiotensin-converting enzyme inhibitor"],
            "arb": ["arb", "angiotensin receptor blocker", "angiotensin ii receptor blocker"],
            "ccb": ["calcium channel blocker", "calcium-channel blocker", "ccb"],
            "diuretic": ["diuretic", "thiazide", "loop diuretic"],
            "statin": ["statin", "hmg-coa reductase inhibitor"],
            
            # Diabetes
            "biguanide": ["biguanide"],
            "sulfonylurea": ["sulfonylurea", "sulphonylurea"],
            "sglt2_inhibitor": ["sglt2 inhibitor", "sglt-2 inhibitor", "sodium-glucose cotransporter-2 inhibitor"],
            "dpp4_inhibitor": ["dpp-4 inhibitor", "dpp4 inhibitor", "dipeptidyl peptidase-4 inhibitor"],
            "glp1_agonist": ["glp-1 agonist", "glp1 agonist", "glucagon-like peptide-1 agonist"],
            
            # Anticoagulants
            "antiplatelet": ["antiplatelet", "anti-platelet"],
            "anticoagulant": ["anticoagulant", "anti-coagulant"],
        }
        
        # Common generic drugs (for exact matching)
        self.common_generics = {
            # Beta-blockers
            "metoprolol", "atenolol", "propranolol", "bisoprolol", "carvedilol", "nebivolol",
            
            # ACE Inhibitors
            "enalapril", "lisinopril", "ramipril", "perindopril", "quinapril",
            
            # ARBs
            "losartan", "valsartan", "telmisartan", "irbesartan", "candesartan",
            
            # CCBs
            "amlodipine", "diltiazem", "verapamil", "nifedipine", "felodipine",
            
            # Diuretics
            "hydrochlorothiazide", "furosemide", "spironolactone", "chlorthalidone",
            
            # Statins
            "atorvastatin", "rosuvastatin", "simvastatin", "pravastatin", "lovastatin",
            
            # Diabetes
            "metformin", "glibenclamide", "gliclazide", "glimepiride",
            "sitagliptin", "vildagliptin", "linagliptin",
            "empagliflozin", "dapagliflozin", "canagliflozin",
            "insulin", "glargine", "aspart",
            
            # Anticoagulants
            "aspirin", "clopidogrel", "warfarin", "rivaroxaban", "apixaban", "dabigatran",
        }
    
    def extract_drug_mentions(self, text: str) -> List[DrugMention]:
        """
        Extract all drug mentions from text.
        
        Args:
            text: Clinical text
            
        Returns:
            List of DrugMention objects
        """
        if self.use_spacy and self.nlp:
            return self._extract_with_spacy(text)
        else:
            return self._extract_with_patterns(text)
    
    def _extract_with_spacy(self, text: str) -> List[DrugMention]:
        """Extract using spaCy biomedical NER."""
        mentions = []
        doc = self.nlp(text)
        
        for ent in doc.ents:
            if ent.label_ == "CHEMICAL":  # BC5CDR labels drugs as CHEMICAL
                mention = DrugMention(
                    text=ent.text,
                    start_pos=ent.start_char,
                    end_pos=ent.end_char,
                    mention_type=self._classify_mention(ent.text.lower()),
                    confidence=0.9,  # spaCy confidence
                    normalized_name=self._normalize_drug_name(ent.text)
                )
                mentions.append(mention)
        
        return mentions
    
    def _extract_with_patterns(self, text: str) -> List[DrugMention]:
        """Extract using enhanced pattern matching."""
        mentions = []
        text_lower = text.lower()
        
        # 1. Extract common generic drugs (exact match)
        for generic in self.common_generics:
            pattern = r'\b' + re.escape(generic) + r'\b'
            for match in re.finditer(pattern, text_lower):
                mention = DrugMention(
                    text=match.group(),
                    start_pos=match.start(),
                    end_pos=match.end(),
                    mention_type="generic",
                    confidence=0.95,
                    normalized_name=generic
                )
                mentions.append(mention)
        
        # 2. Extract brand names
        for brand, generic in self.brand_to_generic.items():
            pattern = r'\b' + re.escape(brand) + r'\b'
            for match in re.finditer(pattern, text_lower):
                mention = DrugMention(
                    text=match.group(),
                    start_pos=match.start(),
                    end_pos=match.end(),
                    mention_type="brand",
                    confidence=0.9,
                    normalized_name=generic
                )
                mentions.append(mention)
        
        # 3. Extract drug classes
        for class_key, class_variants in self.drug_classes.items():
            for variant in class_variants:
                pattern = r'\b' + re.escape(variant) + r's?\b'  # Allow plural
                for match in re.finditer(pattern, text_lower):
                    mention = DrugMention(
                        text=match.group(),
                        start_pos=match.start(),
                        end_pos=match.end(),
                        mention_type="class",
                        confidence=0.85,
                        normalized_name=class_key
                    )
                    mentions.append(mention)
        
        # 4. Extract by suffix patterns (for drugs not in exact list)
        for suffix, drug_class in self.generic_suffixes.items():
            pattern = r'\b\w+' + re.escape(suffix) + r'\b'
            for match in re.finditer(pattern, text_lower):
                drug_name = match.group()
                # Only add if not already found
                if not any(m.text == drug_name for m in mentions):
                    mention = DrugMention(
                        text=drug_name,
                        start_pos=match.start(),
                        end_pos=match.end(),
                        mention_type="generic",
                        confidence=0.8,
                        normalized_name=drug_name
                    )
                    mentions.append(mention)
        
        # Sort by position
        mentions.sort(key=lambda m: m.start_pos)
        
        # Remove duplicates (keep highest confidence)
        unique_mentions = []
        seen_positions = set()
        for mention in mentions:
            if mention.start_pos not in seen_positions:
                unique_mentions.append(mention)
                seen_positions.add(mention.start_pos)
        
        return unique_mentions
    
    def _classify_mention(self, text: str) -> str:
        """Classify mention as generic, brand, or class."""
        if text in self.common_generics:
            return "generic"
        elif text in self.brand_to_generic:
            return "brand"
        else:
            return "class"
    
    def _normalize_drug_name(self, text: str) -> Optional[str]:
        """Normalize drug name to INN."""
        text_lower = text.lower()
        
        # Check if it's a brand name
        if text_lower in self.brand_to_generic:
            return self.brand_to_generic[text_lower]
        
        # Check if it's a known generic
        if text_lower in self.common_generics:
            return text_lower
        
        return None
    
    def get_unique_drugs(self, mentions: List[DrugMention]) -> Set[str]:
        """Get unique drug names from mentions."""
        unique = set()
        for mention in mentions:
            if mention.normalized_name:
                unique.add(mention.normalized_name)
            elif mention.mention_type == "generic":
                unique.add(mention.text.lower())
        return unique


# Demo usage
if __name__ == "__main__":
    ner = MedicalNER(use_spacy=False)
    
    print("=" * 80)
    print("Medical Named Entity Recognition (NER)")
    print("=" * 80)
    print("\nExtracts drug mentions from clinical text")
    print("Supports: Generic names, Brand names, Drug classes")
    
    # Example clinical text
    test_text = """
    Clinical Guideline: Management of Hypertension
    
    First-line therapy should include beta-blockers such as metoprolol or atenolol.
    ACE inhibitors like Lisinopril (Prinivil, Zestril) are recommended for patients
    with diabetes. For resistant hypertension, consider adding amlodipine (Norvasc)
    or a thiazide diuretic such as hydrochlorothiazide.
    
    In India, generic metformin (Glucophage) is widely available at Jan Aushadhi
    stores. Combination therapy with Telma-AM (telmisartan + amlodipine) is
    commonly prescribed.
    """
    
    print("\n" + "=" * 80)
    print("Test Text")
    print("=" * 80)
    print(test_text)
    
    print("\n" + "=" * 80)
    print("Extracted Drug Mentions")
    print("=" * 80)
    
    mentions = ner.extract_drug_mentions(test_text)
    
    for i, mention in enumerate(mentions, 1):
        print(f"\n{i}. {mention.text}")
        print(f"   Type: {mention.mention_type}")
        print(f"   Confidence: {mention.confidence:.2f}")
        if mention.normalized_name:
            print(f"   Normalized: {mention.normalized_name}")
        print(f"   Position: {mention.start_pos}-{mention.end_pos}")
    
    print("\n" + "=" * 80)
    print("Unique Drugs Identified")
    print("=" * 80)
    unique = ner.get_unique_drugs(mentions)
    for drug in sorted(unique):
        print(f"  • {drug}")
    
    print("\n" + "=" * 80)
    print("Statistics")
    print("=" * 80)
    print(f"  Total mentions: {len(mentions)}")
    print(f"  Unique drugs: {len(unique)}")
    
    by_type = {}
    for mention in mentions:
        by_type[mention.mention_type] = by_type.get(mention.mention_type, 0) + 1
    
    print(f"\n  By type:")
    for mtype, count in by_type.items():
        print(f"    {mtype}: {count}")
    
    print("\n" + "=" * 80)
    print("Usage")
    print("=" * 80)
    print("""
# Extract drug mentions
ner = MedicalNER()
mentions = ner.extract_drug_mentions(guideline_text)

# Get unique drugs
unique_drugs = ner.get_unique_drugs(mentions)

# Filter by type
generic_drugs = [m for m in mentions if m.mention_type == "generic"]
brand_names = [m for m in mentions if m.mention_type == "brand"]
drug_classes = [m for m in mentions if m.mention_type == "class"]

# Get normalized names
for mention in mentions:
    if mention.normalized_name:
        print(f"{mention.text} → {mention.normalized_name}")
""")
    
    print("\n" + "=" * 80)
    print("Upgrade to spaCy Biomedical Model")
    print("=" * 80)
    print("""
For better accuracy, install spaCy with BC5CDR model:

pip install spacy
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.1/en_ner_bc5cdr_md-0.5.1.tar.gz

Then use:
ner = MedicalNER(use_spacy=True)

This provides:
- Better entity boundary detection
- Medical context understanding
- Higher confidence scores
- Support for complex drug names
""")
