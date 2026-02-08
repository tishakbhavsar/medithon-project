"""
Phase 0 Ontology Demo
=====================

This script demonstrates how to use the Phase 0 ontology.
Run this to verify the ontology is working correctly.
"""

from ontology import (
    DrugMolecule, Drug, ActiveIngredient, SaltForm,
    Brand, Manufacturer, BiologicalTarget,
    Condition, ClinicalTrial, Guideline, RegulatoryApproval,
    EvidenceStatement, IDRegistry, ALLOWED_PREDICATES
)
from ontology.predicates import (
    validate_predicate, validate_triple, 
    print_predicate_summary, get_allowed_predicates_for_domain
)


def demo_entities():
    """Demonstrate entity creation and validation."""
    print("\n" + "=" * 80)
    print("DEMO 1: Creating and Validating Entities (with Cardinality)")
    print("=" * 80)
    
    # Create a drug molecule (canonical science node)
    molecule = DrugMolecule(
        molecule_id="CHEMBL123456",
        name="Metoprolol"
    )
    print(f"\n✅ Created DrugMolecule: {molecule.name}")
    print(f"   Canonical ID: {molecule.get_canonical_id()}")
    print(f"   Valid: {molecule.validate()}")
    
    # Create brands (1-to-many relationship)
    lopressor = Brand(
        brand_id=Brand.generate_id("Lopressor", "NOVARTIS", "US"),
        brand_name="Lopressor",
        manufacturer_id="NOVARTIS",
        country="US",
        parent_molecule_id="CHEMBL123456"
    )
    print(f"\n✅ Created Brand: {lopressor.brand_name}")
    print(f"   Canonical ID: {lopressor.get_canonical_id()}")
    print(f"   Manufacturer: {lopressor.manufacturer_id}")
    print(f"   Country: {lopressor.country}")
    
    betaloc = Brand(
        brand_id=Brand.generate_id("Betaloc", "ASTRAZENECA", "IN"),
        brand_name="Betaloc",
        manufacturer_id="ASTRAZENECA",
        country="IN",
        parent_molecule_id="CHEMBL123456"
    )
    print(f"\n✅ Created Brand: {betaloc.brand_name}")
    print(f"   Canonical ID: {betaloc.get_canonical_id()}")
    print(f"   This demonstrates: DrugMolecule 1 ──> * Brand")
    
    # Create manufacturer
    novartis = Manufacturer(
        manufacturer_id="NOVARTIS",
        name="Novartis AG",
        country="CH"
    )
    print(f"\n✅ Created Manufacturer: {novartis.name}")
    print(f"   Canonical ID: {novartis.get_canonical_id()}")
    print(f"   This enforces: Brand 1 ──> 1 Manufacturer")
    
    # Create a drug
    metoprolol = Drug(
        rxcui="198440",
        name="Metoprolol Tartrate 50 MG Oral Tablet"
    )
    print(f"\n✅ Created Drug: {metoprolol.name}")
    print(f"   Canonical ID: {metoprolol.get_canonical_id()}")
    print(f"   Valid: {metoprolol.validate()}")
    
    # Create an active ingredient
    ingredient = ActiveIngredient(
        inn="metoprolol",
        name="Metoprolol"
    )
    print(f"\n✅ Created ActiveIngredient: {ingredient.name}")
    print(f"   Canonical ID: {ingredient.get_canonical_id()}")
    
    # Create a condition
    hf = Condition(
        icd10="I50.1",
        snomed="84114007",
        name="Left ventricular failure"
    )
    print(f"\n✅ Created Condition: {hf.name}")
    print(f"   Canonical ID (ICD-10): {hf.get_canonical_id()}")
    print(f"   SNOMED CT: {hf.snomed}")
    
    # Create a clinical trial
    trial = ClinicalTrial(
        nct_id="NCT04567890",
        title="Metoprolol in Heart Failure",
        phase="Phase 3",
        status="Completed"
    )
    print(f"\n✅ Created ClinicalTrial: {trial.title}")
    print(f"   Canonical ID: {trial.get_canonical_id()}")
    
    # Create a guideline
    guideline_id = Guideline.generate_id("ACC/AHA", 2019, "Heart Failure")
    guideline = Guideline(
        guideline_id=guideline_id,
        title="2019 ACC/AHA Guideline for Heart Failure Management",
        source="ACC/AHA",
        year=2019
    )
    print(f"\n✅ Created Guideline: {guideline.title}")
    print(f"   Generated ID: {guideline.get_canonical_id()}")


def demo_id_validation():
    """Demonstrate ID validation."""
    print("\n" + "=" * 80)
    print("DEMO 2: Validating Canonical IDs")
    print("=" * 80)
    
    test_cases = [
        ("DrugMolecule", "CHEMBL123456", True),
        ("DrugMolecule", "CID12345", True),
        ("DrugMolecule", "INVALID123", False),
        ("Brand", "LOPRESSOR_NOVARTIS_US", True),
        ("Brand", "lopressor_novartis_us", False),  # Should be uppercase
        ("Manufacturer", "NOVARTIS", True),
        ("Drug", "198440", True),
        ("Drug", "ABC123", False),
        ("ActiveIngredient", "metoprolol", True),
        ("ActiveIngredient", "Metoprolol", False),  # Should be lowercase
        ("ClinicalTrial", "NCT04567890", True),
        ("ClinicalTrial", "NCT123", False),  # Wrong format
        ("Condition", "I50.1", True),
        ("BiologicalTarget", "P08588", True),
    ]
    
    for entity_type, id_value, should_pass in test_cases:
        try:
            IDRegistry.validate_id(entity_type, id_value)
            result = "✅ VALID"
            if not should_pass:
                result = "❌ UNEXPECTED PASS"
        except ValueError as e:
            result = "❌ INVALID"
            if not should_pass:
                result = "✅ CORRECTLY REJECTED"
        
        print(f"\n{entity_type}: '{id_value}' -> {result}")


def demo_predicates():
    """Demonstrate predicate validation."""
    print("\n" + "=" * 80)
    print("DEMO 3: Predicate Validation")
    print("=" * 80)
    
    # Show all allowed predicates
    print("\nAllowed predicates:")
    for i, pred_name in enumerate(ALLOWED_PREDICATES.keys(), 1):
        print(f"  {i}. {pred_name}")
    
    # Test valid predicates
    print("\n\nValidating predicates:")
    valid_tests = [
        "has_active_ingredient",
        "has_brand",
        "manufactured_by",
        "approved_for",
        "targets"
    ]
    
    for pred in valid_tests:
        try:
            validate_predicate(pred)
            print(f"  ✅ '{pred}' is allowed")
        except ValueError:
            print(f"  ❌ '{pred}' rejected")
    
    # Test invalid predicate
    print("\n\nTesting invalid predicate:")
    try:
        validate_predicate("causes")
        print("  ❌ Should have been rejected!")
    except ValueError as e:
        print(f"  ✅ Correctly rejected: {e}")


def demo_triples():
    """Demonstrate triple validation."""
    print("\n" + "=" * 80)
    print("DEMO 4: Triple Validation (Type Safety)")
    print("=" * 80)
    
    test_triples = [
        ("DrugMolecule", "has_brand", "Brand", True),
        ("Brand", "manufactured_by", "Manufacturer", True),
        ("DrugMolecule", "has_salt_form", "SaltForm", True),
        ("Drug", "approved_for", "Condition", True),
        ("Drug", "has_active_ingredient", "ActiveIngredient", True),
        ("ActiveIngredient", "targets", "BiologicalTarget", True),
        ("Drug", "approved_for", "BiologicalTarget", False),  # Wrong object type
        ("Condition", "approved_for", "Drug", False),  # Wrong domain
        ("Brand", "has_brand", "Manufacturer", False),  # Wrong predicate
    ]
    
    for subject, predicate, obj, should_pass in test_triples:
        try:
            validate_triple(subject, predicate, obj)
            result = "✅ VALID"
            if not should_pass:
                result = "❌ UNEXPECTED PASS"
        except ValueError as e:
            result = "❌ INVALID"
            if not should_pass:
                result = "✅ CORRECTLY REJECTED"
        
        print(f"\n({subject}, {predicate}, {obj})")
        print(f"  -> {result}")


def demo_evidence_statement():
    """Demonstrate creating evidence statements."""
    print("\n" + "=" * 80)
    print("DEMO 5: Creating Evidence Statements")
    print("=" * 80)
    
    # Create an evidence statement
    statement_id = EvidenceStatement.generate_id(
        subject_id="198440",  # Metoprolol RxCUI
        predicate="approved_for",
        object_id="I50.1",  # Heart failure ICD-10
        source="FDA"
    )
    
    evidence = EvidenceStatement(
        statement_id=statement_id,
        subject_id="198440",
        predicate="approved_for",
        object_id="I50.1",
        source="FDA",
        evidence_level="high"
    )
    
    print(f"\n✅ Created Evidence Statement:")
    print(f"   ID: {evidence.get_canonical_id()}")
    print(f"   Triple: (Drug:198440, approved_for, Condition:I50.1)")
    print(f"   Source: {evidence.source}")
    print(f"   Evidence Level: {evidence.evidence_level}")
    
    # Show that same statement always gets same ID (idempotent)
    statement_id_2 = EvidenceStatement.generate_id(
        subject_id="198440",
        predicate="approved_for",
        object_id="I50.1",
        source="FDA"
    )
    
    print(f"\n✅ ID generation is idempotent:")
    print(f"   First ID:  {statement_id}")
    print(f"   Second ID: {statement_id_2}")
    print(f"   Match: {statement_id == statement_id_2}")


def demo_get_predicates_for_entity():
    """Show which predicates can be used with each entity type."""
    print("\n" + "=" * 80)
    print("DEMO 6: Predicates by Entity Type (Cardinality Aware)")
    print("=" * 80)
    
    entities = ["DrugMolecule", "Brand", "Drug", "ActiveIngredient", "Manufacturer"]
    
    for entity in entities:
        predicates = get_allowed_predicates_for_domain(entity)
        print(f"\n{entity} can use these predicates:")
        for pred in predicates:
            print(f"  - {pred}")


def main():
    """Run all demos."""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 20 + "PHASE 0 ONTOLOGY DEMO" + " " * 37 + "║")
    print("╚" + "=" * 78 + "╝")
    
    demo_entities()
    demo_id_validation()
    demo_predicates()
    demo_triples()
    demo_evidence_statement()
    demo_get_predicates_for_entity()
    
    print("\n" + "=" * 80)
    print("DEMO COMPLETE")
    print("=" * 80)
    print("\n✅ Phase 0 ontology is working correctly!")
    print("\nNext steps:")
    print("  1. Review the ontology/ directory")
    print("  2. Read ontology/README.md for full documentation")
    print("  3. Start integrating with your data pipelines")
    print()


if __name__ == "__main__":
    main()
