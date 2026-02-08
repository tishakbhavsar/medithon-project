"""
Phase 5 Integration Demo
=========================

PHASE 5: India Regulatory Anchoring

Demonstrates:
1. CDSCO approval status (regulatory approval)
2. IPC standards (quality standards)
3. Graph pattern: Drug → has_regulatory_status → Approval
4. India vs Global regulatory comparison
5. NO drug duplication principle
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from typing import Dict, List

# Import Phase 5 components
from phase5_regulatory.cdsco_client import CDSCOClient, CDSCODrugEntry
from phase5_regulatory.ipc_client import IPCClient, IPCStandard

# Import ontology
from ontology.entities import DrugMolecule, Approval


def demo_cdsco_approvals():
    """Demo 1: CDSCO approval status."""
    print("=" * 80)
    print("DEMO 1: CDSCO Approval Status")
    print("=" * 80)
    print("\nCentral Drugs Standard Control Organisation (India's FDA)")
    
    cdsco = CDSCOClient()
    
    stats = cdsco.get_statistics()
    print(f"\n📊 CDSCO Database:")
    print(f"  Total drugs: {stats['total_drugs']}")
    print(f"  Approved: {stats['approved']}")
    print(f"  Restricted: {stats['restricted']}")
    
    print(f"\n  By Schedule:")
    for schedule, count in stats['by_schedule'].items():
        schedule_desc = {
            "OTC": "Over-the-counter",
            "H": "Prescription only",
            "H1": "Strict prescription control"
        }.get(schedule, schedule)
        print(f"    {schedule} ({schedule_desc}): {count} drugs")
    
    # Example: Metoprolol
    print("\n📋 Example: Metoprolol")
    entry = cdsco.get_approval_status("metoprolol")
    if entry:
        print(f"  Status: ✅ {entry.approval_status.upper()}")
        print(f"  Approval date: {entry.approval_date}")
        print(f"  Schedule: {entry.schedule}")
        print(f"  Approved indications: {', '.join(entry.approved_indications[:3])}...")


def demo_ipc_standards():
    """Demo 2: IPC quality standards."""
    print("\n\n" + "=" * 80)
    print("DEMO 2: IPC Quality Standards")
    print("=" * 80)
    print("\nIndian Pharmacopoeia Commission - Drug Quality Standards")
    
    ipc = IPCClient()
    
    stats = ipc.get_statistics()
    print(f"\n📊 IPC Database:")
    print(f"  Drugs with standards: {stats['total_drugs']}")
    print(f"  Total salt forms: {stats['total_salt_forms']}")
    print(f"  Total standard strengths: {stats['total_strengths']}")
    
    # Example: Metoprolol
    print("\n📋 Example: Metoprolol IPC Standard")
    metoprolol = ipc.get_standard("metoprolol")
    if metoprolol:
        print(f"  Monograph: {metoprolol.ipc_monograph}")
        print(f"  Salt forms: {', '.join(metoprolol.salt_forms)}")
        print(f"  Standard strengths: {', '.join(metoprolol.standard_strengths)}")
        print(f"\n  Quality parameters:")
        for param, value in list(metoprolol.quality_standards.items())[:2]:
            print(f"    {param}: {value}")


def demo_graph_pattern():
    """Demo 3: Graph pattern - Drug → Approval."""
    print("\n\n" + "=" * 80)
    print("DEMO 3: Graph Pattern - NO Drug Duplication")
    print("=" * 80)
    print("\nDesign principle: Same Drug node, different Approval nodes per country")
    
    cdsco = CDSCOClient()
    
    # Create DrugMolecule (single node)
    drug = DrugMolecule(
        rxcui="6918",
        inn_name="metoprolol",
        molecule_class="beta-blocker"
    )
    
    # Create Approval for India
    approval_india = cdsco.create_approval_entity("metoprolol")
    
    # Simulate FDA approval (USA)
    approval_usa = Approval(
        approval_id=Approval.generate_id("USA", "6918", "FDA"),
        drug_rxcui="6918",
        country="USA",
        regulatory_agency="FDA",
        status="approved",
        approval_date="1978-07-15",
        approved_indications=["hypertension", "angina", "myocardial infarction"],
        restricted_indications=None,
        special_warnings=["Black box warning: Do not abruptly discontinue"],
        formulations_approved=["tablet", "injection"]
    )
    
    print("\n🔷 Single DrugMolecule Node:")
    print(f"  [DrugMolecule]")
    print(f"    rxcui: {drug.rxcui}")
    print(f"    inn_name: {drug.inn_name}")
    print(f"    id: DrugMolecule:{drug.rxcui}")
    
    print("\n  ↓ has_regulatory_status (India)")
    print(f"\n🇮🇳 India Approval:")
    print(f"  [Approval:{approval_india.approval_id}]")
    print(f"    country: {approval_india.country}")
    print(f"    agency: {approval_india.regulatory_agency}")
    print(f"    status: {approval_india.status}")
    print(f"    approved: {len(approval_india.approved_indications)} indications")
    
    print("\n  ↓ has_regulatory_status (USA)")
    print(f"\n🇺🇸 USA Approval:")
    print(f"  [Approval:{approval_usa.approval_id}]")
    print(f"    country: {approval_usa.country}")
    print(f"    agency: {approval_usa.regulatory_agency}")
    print(f"    status: {approval_usa.status}")
    print(f"    has_black_box: {approval_usa.has_black_box_warning()}")
    
    print("\n✅ Key Design:")
    print("  • ONE DrugMolecule node (RxCUI:6918)")
    print("  • MULTIPLE Approval nodes (one per country)")
    print("  • NO duplication of drug entities")
    print("  • Different regulatory truth per country")


def demo_regulatory_differences():
    """Demo 4: India vs Global regulatory differences."""
    print("\n\n" + "=" * 80)
    print("DEMO 4: Regulatory Differences - India vs USA")
    print("=" * 80)
    
    cdsco = CDSCOClient()
    ipc = IPCClient()
    
    print("\n🔬 Case Study: Metformin")
    
    # India
    print("\n🇮🇳 India (CDSCO + IPC):")
    cdsco_entry = cdsco.get_approval_status("metformin")
    ipc_standard = ipc.get_standard("metformin")
    
    if cdsco_entry:
        print(f"  CDSCO Status: {cdsco_entry.approval_status}")
        print(f"  Approval: {cdsco_entry.approval_date}")
        print(f"  Schedule: {cdsco_entry.schedule}")
        print(f"  Restricted for: {', '.join(cdsco_entry.restricted_indications)}")
    
    if ipc_standard:
        print(f"  IPC Salt forms: {', '.join(ipc_standard.salt_forms)}")
        print(f"  IPC Strengths: {', '.join(ipc_standard.standard_strengths)}")
    
    # USA (simulated)
    print("\n🇺🇸 USA (FDA):")
    print(f"  FDA Status: approved")
    print(f"  Approval: 1994-12-29")
    print(f"  Schedule: Prescription only")
    print(f"  Black Box Warning: ✅ Lactic acidosis risk")
    print(f"  Restricted for: Renal impairment (eGFR <30)")
    
    # Comparison
    print("\n" + "=" * 60)
    print("Regulatory Comparison")
    print("=" * 60)
    print(f"{'Aspect':<30} {'India (CDSCO)':<15} {'USA (FDA)':<15}")
    print("-" * 60)
    print(f"{'Approval date':<30} {'1994-11-05':<15} {'1994-12-29':<15}")
    print(f"{'Schedule':<30} {'H':<15} {'Rx':<15}")
    print(f"{'Black box warning':<30} {'No':<15} {'Yes':<15}")
    print(f"{'Standard strengths':<30} {'500,850,1000':<15} {'500,850,1000':<15}")
    print("=" * 60)
    
    print("\n💡 Key Insights:")
    print("""
  1. Similar approval timeline (within 2 months)
  2. USA has stricter black box warning for lactic acidosis
  3. India has IPC quality standards (not present in USA)
  4. Both restrict use in renal impairment
  5. Same standard strengths globally
""")


def demo_full_integration():
    """Demo 5: Complete Phase 1-5 integration."""
    print("\n\n" + "=" * 80)
    print("DEMO 5: Full Phase 1-5 Integration")
    print("=" * 80)
    print("\nComplete workflow: Drug → MOA → Evidence → Guidelines → Regulatory")
    
    cdsco = CDSCOClient()
    ipc = IPCClient()
    
    # Phase 1: Drug Extraction (simulated)
    print("\n" + "=" * 60)
    print("Phase 1: Drug Extraction")
    print("=" * 60)
    print("Query: Treatment for hypertension")
    print("Extracted drug: Metoprolol (RxCUI: 6918)")
    
    # Phase 2: MOA (simulated)
    print("\n" + "=" * 60)
    print("Phase 2: Mechanism of Action")
    print("=" * 60)
    print("Class: Beta-blocker")
    print("Target: ADRB1 (β1-adrenergic receptor)")
    print("Mechanism: Selective β1-receptor antagonist")
    
    # Phase 3: Evidence (simulated)
    print("\n" + "=" * 60)
    print("Phase 3: Clinical Evidence")
    print("=" * 60)
    print("RCTs: 23 trials")
    print("Effect: -12.8 mmHg systolic BP")
    print("Quality: High (GRADE)")
    
    # Phase 4: Guidelines (simulated)
    print("\n" + "=" * 60)
    print("Phase 4: Clinical Guidelines")
    print("=" * 60)
    print("ICMR (India): First-line, Class I, Level A")
    print("WHO (Global): Second-line, Conditional")
    print("NLEM: ✅ Yes (2022)")
    print("Jan Aushadhi: ₹90/month")
    
    # Phase 5: Regulatory
    print("\n" + "=" * 60)
    print("Phase 5: Regulatory Status")
    print("=" * 60)
    
    cdsco_entry = cdsco.get_approval_status("metoprolol")
    ipc_standard = ipc.get_standard("metoprolol")
    
    if cdsco_entry:
        print(f"🇮🇳 CDSCO (India):")
        print(f"  Status: ✅ {cdsco_entry.approval_status.upper()}")
        print(f"  Approval: {cdsco_entry.approval_date}")
        print(f"  Schedule: {cdsco_entry.schedule} (prescription required)")
        print(f"  Indications: {len(cdsco_entry.approved_indications)} approved")
    
    if ipc_standard:
        print(f"\n📋 IPC Standards:")
        print(f"  Salt forms: {', '.join(ipc_standard.salt_forms)}")
        print(f"  Strengths: {', '.join(ipc_standard.standard_strengths)}")
        print(f"  Quality: Assay {ipc_standard.quality_standards.get('assay', 'N/A')}")
    
    # Final synthesis
    print("\n" + "=" * 80)
    print("FINAL ANSWER SYNTHESIS")
    print("=" * 80)
    print("""
Question: Is metoprolol suitable for hypertension treatment in India?

✅ YES - Comprehensive approval:

📋 Clinical Evidence (Phase 3):
   • 23 RCTs, high quality
   • -12.8 mmHg BP reduction

🇮🇳 India Guidelines (Phase 4):
   • ICMR: First-line (Class I, Level A)
   • NLEM: ✅ Available
   • Cost: ₹90/month at Jan Aushadhi

🏛️ Regulatory Status (Phase 5):
   • CDSCO: ✅ APPROVED since 1995
   • Schedule H (prescription required)
   • 5 approved indications including hypertension
   • IPC standards: 2 salt forms, 3 strengths available
   • Quality assured: Assay 98-102%

🌍 Global Context:
   • FDA (USA): Approved since 1978
   • WHO: Second-line recommendation
   • Different regulatory positioning but same approval

✅ RECOMMENDATION:
   Metoprolol is clinically effective, guideline-recommended,
   regulatory-approved, and affordable in India.
   
   Safe to prescribe with proper patient selection.
""")


def demo_no_duplication_principle():
    """Demo 6: Emphasize no duplication principle."""
    print("\n\n" + "=" * 80)
    print("DEMO 6: No Duplication Principle")
    print("=" * 80)
    
    print("""
❌ WRONG APPROACH (Drug duplication):
    [DrugMolecule:metoprolol_india (RxCUI:6918)]
    [DrugMolecule:metoprolol_usa (RxCUI:6918)]
    [DrugMolecule:metoprolol_uk (RxCUI:6918)]
    
    Problems:
    • Same molecule, duplicate nodes
    • Data inconsistency
    • Query complexity
    • No single source of truth

✅ CORRECT APPROACH (Regulatory edges):
    [DrugMolecule:metoprolol (RxCUI:6918)]
      ├─ has_regulatory_status → [Approval:india_6918_cdsco]
      ├─ has_regulatory_status → [Approval:usa_6918_fda]
      └─ has_regulatory_status → [Approval:uk_6918_mhra]
    
    Benefits:
    • Single molecule node
    • Different regulatory truth per country
    • Clean graph traversal
    • Single source of molecular truth

Graph Query Examples:
    # Check if approved in India
    MATCH (drug:DrugMolecule {rxcui: "6918"})
          -[:has_regulatory_status]->
          (approval:Approval {country: "India", status: "approved"})
    RETURN drug, approval
    
    # Compare regulatory status across countries
    MATCH (drug:DrugMolecule {rxcui: "6918"})
          -[:has_regulatory_status]->
          (approval:Approval)
    RETURN approval.country, approval.status, approval.approval_date
""")


def main():
    """Run all Phase 5 demos."""
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 23 + "PHASE 5 INTEGRATION DEMO" + " " * 31 + "║")
    print("║" + " " * 78 + "║")
    print("║  India Regulatory Anchoring: CDSCO + IPC Standards" + " " * 27 + "║")
    print("╚" + "=" * 78 + "╝")
    
    try:
        demo_cdsco_approvals()
        demo_ipc_standards()
        demo_graph_pattern()
        demo_regulatory_differences()
        demo_full_integration()
        demo_no_duplication_principle()
        
        print("\n\n" + "=" * 80)
        print("✅ Phase 5 Demo Complete")
        print("=" * 80)
        print("""
Phase 5 Components Demonstrated:
  ✅ CDSCO approval status (10 drugs)
  ✅ IPC quality standards (5 drugs)
  ✅ Graph pattern: Drug → has_regulatory_status → Approval
  ✅ NO drug duplication (same Drug, different Approvals)
  ✅ India vs Global regulatory comparison
  ✅ Complete Phase 1-5 integration

Design Principles:
  • Single DrugMolecule node per drug
  • Multiple Approval nodes (one per country)
  • Regulatory truth is localized, not global
  • Clean graph traversal patterns

Next Phase:
  Phase 6: Evidence Interpretation Layer
    • Derived knowledge (EvidenceStatement)
    • Comparative edges (preferred_over, equivalent_to)
    • Confidence scores
    • Meta-analysis synthesis
""")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
