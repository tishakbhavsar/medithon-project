"""
ESI (Employee State Insurance) Scheme Ingestion Pipeline

ESI is a social security scheme for Indian workers earning up to Rs.21,000/month.
Covers ~13 crore beneficiaries with comprehensive health insurance.

Key Features:
- Own hospitals + empanelled facilities
- Different formulary from NLEM (includes more drugs)
- No premium for workers earning <Rs.137/day
- Free treatment at ESI facilities
- Maternity, disability, unemployment benefits included
"""

import sys
import os
from typing import List, Dict, Tuple
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from ontology.entities import InsurancePlan
from phase6_admin_financial.pipelines.base_insurance_pipeline import (
    BaseInsurancePipeline,
    FileBasedInsuranceDataSource,
)


class ESIIngestionPipeline(BaseInsurancePipeline):
    """
    ESI-specific insurance plan ingestion
    
    ESI formulary is broader than NLEM - includes:
    - All NLEM drugs
    - Additional generic medicines
    - Some branded drugs for specific conditions
    """
    
    def __init__(self, data_source):
        super().__init__(data_source)
        self.scheme_name = "ESI"
    
    def create_insurance_plan(self, formulary: List[Dict]) -> InsurancePlan:
        """Create ESI insurance plan entity"""
        
        # Extract drug names from formulary
        drug_names = [item.get('drug_name', item.get('inn_name', '')) 
                      for item in formulary if item.get('drug_name') or item.get('inn_name')]
        
        # Create ESI plan
        esi_plan = InsurancePlan(
            plan_id="ESI_2024",
            plan_name="Employee State Insurance Corporation",
            plan_type="government",
            coverage_tier="comprehensive",
            formulary_list=drug_names,
            metadata={
                'scheme_type': 'social_security',
                'eligibility_criteria': 'Workers earning up to Rs.21,000/month',
                'beneficiary_count': 130000000,  # 13 crore
                'copay_percentage': 0.0,
                'annual_limit_inr': None,  # Unlimited at ESI facilities
                'prior_auth_required': False,
                'own_hospitals': True,
                'empanelled_hospitals': True,
                'premium_required': False,  # Employer pays
                'website': 'https://esic.nic.in/',
                'contact': '1800-11-2526',
                'coverage_areas': [
                    'Medical care',
                    'Maternity benefits',
                    'Disability benefits',
                    'Unemployment allowance',
                    'Funeral expenses',
                ],
                'facility_types': [
                    'ESI Hospitals',
                    'ESI Dispensaries',
                    'Empanelled private hospitals',
                    'Diagnostic centers',
                ],
                'created_date': datetime.now().isoformat(),
                'data_source': 'ESI Essential Medicines List 2024',
            }
        )
        
        return esi_plan


def create_sample_esi_data():
    """
    Create sample ESI formulary data
    
    ESI formulary includes:
    - All NLEM drugs (20 in our sample)
    - Additional drugs for industrial workers (pain relief, injury care)
    - Vaccines and preventive medicines
    """
    import csv
    import os
    
    output_path = "data/raw/esi_formulary_sample.csv"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # ESI formulary - NLEM + additional drugs for industrial workers
    esi_drugs = [
        # NLEM drugs (diabetes, cardiovascular)
        {'drug_name': 'Metformin', 'category': 'Medicines for Diabetes', 'coverage': 'Full'},
        {'drug_name': 'Glimepiride', 'category': 'Medicines for Diabetes', 'coverage': 'Full'},
        {'drug_name': 'Insulin Human', 'category': 'Medicines for Diabetes', 'coverage': 'Full'},
        {'drug_name': 'Amlodipine', 'category': 'Cardiovascular Medicines', 'coverage': 'Full'},
        {'drug_name': 'Atenolol', 'category': 'Cardiovascular Medicines', 'coverage': 'Full'},
        {'drug_name': 'Atorvastatin', 'category': 'Cardiovascular Medicines', 'coverage': 'Full'},
        {'drug_name': 'Enalapril', 'category': 'Cardiovascular Medicines', 'coverage': 'Full'},
        {'drug_name': 'Lisinopril', 'category': 'Cardiovascular Medicines', 'coverage': 'Full'},
        {'drug_name': 'Metoprolol', 'category': 'Cardiovascular Medicines', 'coverage': 'Full'},
        {'drug_name': 'Simvastatin', 'category': 'Cardiovascular Medicines', 'coverage': 'Full'},
        
        # Analgesics (important for industrial workers)
        {'drug_name': 'Aspirin', 'category': 'Analgesics', 'coverage': 'Full'},
        {'drug_name': 'Diclofenac', 'category': 'Analgesics', 'coverage': 'Full'},
        {'drug_name': 'Paracetamol', 'category': 'Analgesics', 'coverage': 'Full'},
        {'drug_name': 'Ibuprofen', 'category': 'Analgesics', 'coverage': 'Full'},  # Extra
        
        # Antibiotics
        {'drug_name': 'Amoxicillin', 'category': 'Antibacterials', 'coverage': 'Full'},
        {'drug_name': 'Azithromycin', 'category': 'Antibacterials', 'coverage': 'Full'},
        {'drug_name': 'Ciprofloxacin', 'category': 'Antibacterials', 'coverage': 'Full'},
        {'drug_name': 'Doxycycline', 'category': 'Antibacterials', 'coverage': 'Full'},  # Extra
        
        # Gastric medicines
        {'drug_name': 'Omeprazole', 'category': 'Medicines for Gastric Disorders', 'coverage': 'Full'},
        {'drug_name': 'Ranitidine', 'category': 'Medicines for Gastric Disorders', 'coverage': 'Full'},
        
        # Additional ESI-specific drugs for industrial workers
        {'drug_name': 'Tetanus Toxoid', 'category': 'Vaccines', 'coverage': 'Full'},
        {'drug_name': 'Hepatitis B Vaccine', 'category': 'Vaccines', 'coverage': 'Full'},
        {'drug_name': 'Povidone Iodine', 'category': 'Antiseptics', 'coverage': 'Full'},
        {'drug_name': 'Chlorhexidine', 'category': 'Antiseptics', 'coverage': 'Full'},
        {'drug_name': 'Oral Rehydration Salts', 'category': 'Rehydration', 'coverage': 'Full'},
        
        # Occupational health drugs
        {'drug_name': 'Salbutamol', 'category': 'Respiratory', 'coverage': 'Full'},
        {'drug_name': 'Cetirizine', 'category': 'Antihistamines', 'coverage': 'Full'},
        {'drug_name': 'Betamethasone', 'category': 'Corticosteroids', 'coverage': 'Full'},
        {'drug_name': 'Mupirocin', 'category': 'Topical Antibiotics', 'coverage': 'Full'},
        {'drug_name': 'Vitamin B Complex', 'category': 'Vitamins', 'coverage': 'Full'},
    ]
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['drug_name', 'category', 'coverage'])
        writer.writeheader()
        writer.writerows(esi_drugs)
    
    print(f"[OK] Created ESI formulary sample: {output_path}")
    return output_path


def run_esi_ingestion() -> Tuple[ESIIngestionPipeline, InsurancePlan]:
    """
    Main pipeline execution for ESI
    
    Returns:
        Tuple of (pipeline, esi_plan)
    """
    print("\n" + "=" * 60)
    print("ESI Insurance Plan Ingestion")
    print("=" * 60)
    print()
    
    # Create sample data if needed
    csv_path = "data/raw/esi_formulary_sample.csv"
    if not os.path.exists(csv_path):
        csv_path = create_sample_esi_data()
    
    # Create data source
    data_source = FileBasedInsuranceDataSource(
        file_path=csv_path,
        file_type='csv',
        drug_column='drug_name'
    )
    
    # Create pipeline
    pipeline = ESIIngestionPipeline(data_source)
    
    # Load and create plan
    esi_plan = pipeline.load_and_create_plan()
    
    # Show summary
    print("\n" + "=" * 60)
    print("ESI Plan Summary")
    print("=" * 60)
    summary = pipeline.get_coverage_summary(esi_plan)
    print(f"\n>> Plan Details:")
    print(f"   - Plan ID: {summary['plan_id']}")
    print(f"   - Plan Name: {summary['plan_name']}")
    print(f"   - Type: {summary['plan_type']}")
    print(f"   - Coverage Tier: {summary['coverage_tier']}")
    print(f"   - Total Drugs: {summary['total_drugs']}")
    print(f"   - Copay: {summary['copay']}%")
    print(f"   - Annual Limit: {summary['annual_limit'] or 'Unlimited at ESI facilities'}")
    print(f"   - Prior Auth: {summary['prior_auth_required']}")
    
    print(f"\n>> ESI-Specific Features:")
    print(f"   - Beneficiaries: 13 crore workers")
    print(f"   - Own Hospitals: Yes (158 hospitals, 1,500+ dispensaries)")
    print(f"   - Premium: Employer-paid (3.25% of wages)")
    print(f"   - Coverage: Medical + Maternity + Disability + Unemployment")
    
    return pipeline, esi_plan


if __name__ == "__main__":
    pipeline, esi_plan = run_esi_ingestion()
    
    # Test drug coverage
    print("\n" + "=" * 60)
    print("Sample Coverage Checks")
    print("=" * 60)
    
    test_drugs = ['Metformin', 'Ibuprofen', 'Salbutamol', 'Morphine']
    
    for drug in test_drugs:
        coverage = pipeline.check_drug_coverage(drug, esi_plan)
        print(f"\n{drug}:")
        print(f"   Covered: {coverage['covered']}")
        print(f"   Copay: {coverage['copay_percentage']}%")
    
    print("\n[OK] ESI ingestion complete!")
