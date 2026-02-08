"""
Phase 1 — Brand Resolution Algorithm
=====================================

THE CORE: 5-step resolution from brand name → DrugMolecule

Input:  "Calpol 500 Tablet"
Output: Brand → SaltForm → DrugMolecule (with confidence)

This is where you WIN OR LOSE the entire system.
"""

import re
from typing import Optional, List, Dict, Tuple
from dataclasses import dataclass, field

from ontology import DrugMolecule, SaltForm, Brand, Manufacturer
from .rxnorm_client import get_rxnorm_client, RxNormResult
from .inn_validator import get_inn_validator


@dataclass
class BrandParseResult:
    """Result of parsing a brand string."""
    brand_name: str
    strength: Optional[str] = None
    formulation: Optional[str] = None
    manufacturer: Optional[str] = None
    
    @property
    def clean_brand_name(self) -> str:
        """Get brand name without strength/formulation."""
        return self.brand_name


@dataclass
class ResolutionResult:
    """
    Complete resolution result with confidence scores.
    
    This is what Phase 1 produces for every brand.
    """
    # Entities created
    molecule: Optional[DrugMolecule] = None
    salt_forms: List[SaltForm] = field(default_factory=list)
    brand: Optional[Brand] = None
    manufacturer: Optional[Manufacturer] = None
    
    # Resolution metadata
    source_count: int = 0
    inn_verified: bool = False
    rxnorm_verified: bool = False
    confidence_score: float = 0.0
    
    # Error tracking
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    def is_valid(self) -> bool:
        """Check if resolution was successful."""
        return self.molecule is not None and len(self.salt_forms) > 0
    
    def is_fdc(self) -> bool:
        """Check if this is a Fixed-Dose Combination."""
        return len(self.salt_forms) > 1
    
    def calculate_confidence(self) -> float:
        """
        Calculate confidence score (0.0 to 1.0).
        
        Factors:
        - RxNorm verification: +0.4
        - INN verification: +0.3
        - Source count: +0.3 (scaled)
        """
        score = 0.0
        
        if self.rxnorm_verified:
            score += 0.4
        
        if self.inn_verified:
            score += 0.3
        
        # Source count contribution (max 3 sources = 0.3)
        source_score = min(self.source_count / 3.0, 1.0) * 0.3
        score += source_score
        
        self.confidence_score = min(score, 1.0)
        return self.confidence_score


class BrandResolver:
    """
    THE CORE RESOLUTION ALGORITHM.
    
    Implements the 5-step process:
    1. Parse brand string
    2. India brand lookup (placeholder for now)
    3. INN validation
    4. RxNorm resolution
    5. Graph creation
    """
    
    def __init__(self):
        """Initialize resolver with clients."""
        self.rxnorm = get_rxnorm_client()
        self.inn_validator = get_inn_validator()
        
        # India brand mapping (Phase 1: hardcoded examples, later: database)
        self.india_brands = self._load_india_brands()
    
    def _load_india_brands(self) -> Dict[str, Dict]:
        """
        Load India brand database.
        
        Phase 1: Hardcoded examples
        Phase 2+: Load from CDSCO/IPC/1mg datasets
        """
        return {
            # Format: "BRAND_NAME": {"ingredient": "INN", "manufacturer": "COMPANY"}
            "calpol": {
                "ingredient": "paracetamol",
                "salt": None,
                "manufacturer": "GSK"
            },
            "dolo": {
                "ingredient": "paracetamol",
                "salt": None,
                "manufacturer": "MICRO_LABS"
            },
            "telma": {
                "ingredient": "telmisartan",
                "salt": None,
                "manufacturer": "GLENMARK"
            },
            "telma-am": {
                "ingredients": ["telmisartan", "amlodipine"],  # FDC
                "salts": [None, None],
                "manufacturer": "GLENMARK",
                "is_fdc": True
            },
            "metolar": {
                "ingredient": "metoprolol",
                "salt": "succinate",
                "manufacturer": "CIPLA"
            },
            "betaloc": {
                "ingredient": "metoprolol",
                "salt": "tartrate",
                "manufacturer": "ASTRAZENECA"
            },
        }
    
    def parse_brand_string(self, brand_string: str) -> BrandParseResult:
        """
        STEP 1: Parse brand string to extract components.
        
        Args:
            brand_string: e.g., "Calpol 500 Tablet"
            
        Returns:
            BrandParseResult with parsed components
        """
        # Extract strength (numbers + unit)
        strength_pattern = r'(\d+(?:\.\d+)?)\s*(mg|mcg|g|ml|%)?'
        strength_match = re.search(strength_pattern, brand_string, re.IGNORECASE)
        strength = strength_match.group(0) if strength_match else None
        
        # Extract formulation
        formulations = [
            "tablet", "tablets", "capsule", "capsules",
            "injection", "syrup", "suspension", "solution",
            "cream", "ointment", "gel", "drops", "spray"
        ]
        
        formulation = None
        brand_string_lower = brand_string.lower()
        for form in formulations:
            if form in brand_string_lower:
                formulation = form
                break
        
        # Extract brand name (remove strength and formulation)
        brand_name = brand_string
        if strength:
            brand_name = brand_name.replace(strength_match.group(0), "")
        if formulation:
            brand_name = brand_name.lower().replace(formulation, "")
        
        brand_name = brand_name.strip()
        
        return BrandParseResult(
            brand_name=brand_name,
            strength=strength,
            formulation=formulation
        )
    
    def lookup_india_brand(self, brand_name: str) -> Optional[Dict]:
        """
        STEP 2: Look up brand in India database.
        
        Args:
            brand_name: Brand name to look up
            
        Returns:
            Brand info dict if found
        """
        brand_key = brand_name.lower().strip()
        return self.india_brands.get(brand_key)
    
    def validate_inn(self, inn: str) -> bool:
        """
        STEP 3: Validate INN name.
        
        Args:
            inn: INN name to validate
            
        Returns:
            True if valid INN
        """
        return self.inn_validator.validate(inn)
    
    def resolve_rxnorm(self, inn: str) -> Optional[RxNormResult]:
        """
        STEP 4: Resolve INN to RxCUI.
        
        Args:
            inn: INN name
            
        Returns:
            RxNormResult if found
        """
        return self.rxnorm.get_rxcui(inn)
    
    def create_entities(
        self,
        parsed: BrandParseResult,
        india_info: Dict,
        rxnorm_result: RxNormResult
    ) -> ResolutionResult:
        """
        STEP 5: Create ontology entities (graph creation).
        
        Args:
            parsed: Parsed brand info
            india_info: India brand database info
            rxnorm_result: RxNorm resolution result
            
        Returns:
            ResolutionResult with all entities
        """
        result = ResolutionResult()
        
        # Handle FDC (Fixed-Dose Combination)
        is_fdc = india_info.get("is_fdc", False)
        
        if is_fdc:
            # FDC: multiple ingredients
            ingredients = india_info.get("ingredients", [])
            salts = india_info.get("salts", [])
            
            # For FDC, we need to resolve each ingredient
            for i, ing in enumerate(ingredients):
                # Validate INN
                inn_valid = self.validate_inn(ing)
                result.inn_verified = result.inn_verified or inn_valid
                
                # Resolve RxNorm
                rx_result = self.resolve_rxnorm(ing)
                if rx_result:
                    result.rxnorm_verified = True
                    
                    # Create DrugMolecule (for first ingredient, use as primary)
                    if i == 0 and not result.molecule:
                        result.molecule = DrugMolecule(
                            rxcui=rx_result.rxcui,
                            inn_name=ing
                        )
                    
                    # Create SaltForm
                    salt_suffix = f"_{salts[i]}" if salts[i] else ""
                    salt_form = SaltForm(
                        salt_name=f"{ing}{salt_suffix}",
                        name=f"{ing.title()}{' ' + salts[i].title() if salts[i] else ''}",
                        molecular_variant_of=rx_result.rxcui
                    )
                    result.salt_forms.append(salt_form)
        
        else:
            # Single ingredient
            ingredient = india_info.get("ingredient")
            salt = india_info.get("salt")
            
            # Validate INN
            result.inn_verified = self.validate_inn(ingredient)
            
            # Use provided RxNorm result
            result.rxnorm_verified = rxnorm_result is not None
            
            if rxnorm_result:
                # Create DrugMolecule
                result.molecule = DrugMolecule(
                    rxcui=rxnorm_result.rxcui,
                    inn_name=ingredient
                )
                
                # Create SaltForm
                salt_suffix = f"_{salt}" if salt else ""
                salt_form = SaltForm(
                    salt_name=f"{ingredient}{salt_suffix}",
                    name=f"{ingredient.title()}{' ' + salt.title() if salt else ''}",
                    molecular_variant_of=rxnorm_result.rxcui
                )
                result.salt_forms.append(salt_form)
        
        # Create Manufacturer
        mfr_name = india_info.get("manufacturer", "UNKNOWN")
        result.manufacturer = Manufacturer(
            manufacturer_id=mfr_name,
            name=mfr_name.replace("_", " ").title(),
            country="IN"
        )
        
        # Create Brand
        brand_id = f"{parsed.brand_name.upper()}_{mfr_name}_IN"
        result.brand = Brand(
            brand_id=brand_id,
            brand_name=parsed.brand_name,
            manufacturer_id=mfr_name,
            marketed_country="IN",
            formulation=parsed.formulation,
            strength=parsed.strength,
            is_fdc=is_fdc,
            source_count=1,  # Phase 1: only one source
            inn_verified=result.inn_verified,
            rxnorm_verified=result.rxnorm_verified
        )
        
        # Calculate confidence
        result.calculate_confidence()
        
        return result
    
    def resolve(self, brand_string: str) -> ResolutionResult:
        """
        Complete resolution: brand string → entities.
        
        This is THE METHOD that implements the full 5-step algorithm.
        
        Args:
            brand_string: e.g., "Calpol 500 Tablet"
            
        Returns:
            ResolutionResult with all entities and confidence
        """
        result = ResolutionResult()
        
        try:
            # STEP 1: Parse
            parsed = self.parse_brand_string(brand_string)
            
            # STEP 2: India brand lookup
            india_info = self.lookup_india_brand(parsed.brand_name)
            if not india_info:
                result.errors.append(f"Brand '{parsed.brand_name}' not found in India database")
                return result
            
            result.source_count += 1
            
            # Handle FDC vs single ingredient
            is_fdc = india_info.get("is_fdc", False)
            
            if is_fdc:
                # FDC: validate and resolve all ingredients
                ingredients = india_info.get("ingredients", [])
                if not ingredients:
                    result.errors.append("FDC has no ingredients listed")
                    return result
                
                # For now, use first ingredient as primary
                primary_ingredient = ingredients[0]
                
                # STEP 3: INN validation
                for ing in ingredients:
                    if not self.validate_inn(ing):
                        result.warnings.append(f"INN '{ing}' not in WHO list")
                
                # STEP 4: RxNorm resolution (primary ingredient)
                rxnorm_result = self.resolve_rxnorm(primary_ingredient)
                if not rxnorm_result:
                    result.errors.append(f"RxNorm resolution failed for '{primary_ingredient}'")
                    # Continue anyway with partial data
            
            else:
                # Single ingredient
                ingredient = india_info.get("ingredient")
                if not ingredient:
                    result.errors.append("No ingredient found in India brand data")
                    return result
                
                # STEP 3: INN validation
                if not self.validate_inn(ingredient):
                    result.warnings.append(f"INN '{ingredient}' not in WHO list")
                
                # STEP 4: RxNorm resolution
                rxnorm_result = self.resolve_rxnorm(ingredient)
                if not rxnorm_result:
                    result.errors.append(f"RxNorm resolution failed for '{ingredient}'")
                    return result
            
            # STEP 5: Create entities
            result = self.create_entities(parsed, india_info, rxnorm_result)
            
        except Exception as e:
            result.errors.append(f"Resolution failed: {str(e)}")
        
        return result


# Global resolver instance
_resolver = None

def get_resolver() -> BrandResolver:
    """Get singleton resolver instance."""
    global _resolver
    if _resolver is None:
        _resolver = BrandResolver()
    return _resolver
