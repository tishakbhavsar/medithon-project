"""
Private Insurance Policy Ingestion Pipeline

Creates insurance plan entities for private health insurance companies.

Major Private Insurers in India:
- Star Health Insurance
- ICICI Lombard
- HDFC Ergo
- Max Bupa
- Care Health Insurance
- Bajaj Allianz
- Niva Bupa (formerly Max Bupa)
"""

import sys
import os
from typing import List, Dict, Tuple, Any
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from ontology.entities import InsurancePlan
from phase6_admin_financial.pipelines.base_insurance_pipeline import (
    BaseInsurancePipeline,
    ConfigurableInsurancePipeline,
    FileBasedInsuranceDataSource,
)


# Private insurance configurations - Major Indian Insurers
PRIVATE_INSURANCE_CONFIGS = {
    'star_health_comprehensive': {
        'plan_id': 'STAR_COMPREHENSIVE_2024',
        'plan_name': 'Star Comprehensive Insurance',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 10.0,
        'annual_limit_inr': 1000000,  # 10 lakh
        'prior_auth_required': True,
        'network_hospitals': 14000,
        'cashless_facility': True,
        'room_rent_limit_inr': 5000,  # Per day
        'icu_limit_inr': 10000,  # Per day
        'pre_existing_waiting_period_years': 3,
        'disease_waiting_period_days': 30,
        'insurer': 'Star Health Insurance',
        'premium_estimate_inr_yearly': 12000,  # 35-year-old, no tobacco
        'website': 'https://www.starhealth.in/',
        'features': ['No medical check-up up to 45 years', 'Worldwide coverage', 'Daily cash allowance'],
        'market_share_percentage': 16.2,  # Largest standalone health insurer
    },
    'icici_lombard_complete': {
        'plan_id': 'ICICI_COMPLETE_2024',
        'plan_name': 'ICICI Lombard Complete Health Insurance',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 20.0,
        'annual_limit_inr': 500000,  # 5 lakh
        'prior_auth_required': True,
        'network_hospitals': 7000,
        'cashless_facility': True,
        'room_rent_limit_inr': 3000,
        'icu_limit_inr': 6000,
        'pre_existing_waiting_period_years': 4,
        'disease_waiting_period_days': 30,
        'insurer': 'ICICI Lombard',
        'premium_estimate_inr_yearly': 9000,
        'website': 'https://www.icicilombard.com/',
        'features': ['Wellness discount', 'Multi-year discount', 'Restore benefit'],
        'market_share_percentage': 7.8,
    },
    'hdfc_ergo_optima': {
        'plan_id': 'HDFC_OPTIMA_2024',
        'plan_name': 'HDFC Ergo Optima Secure',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 0.0,  # Zero copay option
        'annual_limit_inr': 2000000,  # 20 lakh
        'prior_auth_required': True,
        'network_hospitals': 10000,
        'cashless_facility': True,
        'room_rent_limit_inr': None,  # No room rent limit
        'icu_limit_inr': None,
        'pre_existing_waiting_period_years': 2,
        'disease_waiting_period_days': 30,
        'insurer': 'HDFC Ergo',
        'premium_estimate_inr_yearly': 18000,
        'website': 'https://www.hdfcergo.com/',
        'features': ['Auto restore benefit', 'No room rent capping', 'Maternity cover'],
        'market_share_percentage': 6.5,
    },
    'care_health_supreme': {
        'plan_id': 'CARE_SUPREME_2024',
        'plan_name': 'Care Supreme',
        'plan_type': 'private',
        'coverage_tier': 'premium',
        'copay_percentage': 0.0,
        'annual_limit_inr': 5000000,  # 50 lakh
        'prior_auth_required': True,
        'network_hospitals': 18000,
        'cashless_facility': True,
        'room_rent_limit_inr': None,
        'icu_limit_inr': None,
        'pre_existing_waiting_period_years': 1,
        'disease_waiting_period_days': 30,
        'insurer': 'Care Health Insurance',
        'premium_estimate_inr_yearly': 35000,
        'website': 'https://www.careinsurance.com/',
        'features': ['Unlimited automatic restoration', 'International coverage', 'Second opinion'],
        'market_share_percentage': 5.2,
    },
    'bajaj_allianz_health_guard': {
        'plan_id': 'BAJAJ_HEALTHGUARD_2024',
        'plan_name': 'Bajaj Allianz Health Guard',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 10.0,
        'annual_limit_inr': 750000,  # 7.5 lakh
        'prior_auth_required': True,
        'network_hospitals': 6500,
        'cashless_facility': True,
        'room_rent_limit_inr': 4000,
        'icu_limit_inr': 8000,
        'pre_existing_waiting_period_years': 3,
        'disease_waiting_period_days': 30,
        'insurer': 'Bajaj Allianz',
        'premium_estimate_inr_yearly': 10500,
        'website': 'https://www.bajajallianz.com/',
        'features': ['Copay waiver for wellness program', 'Day care procedures', 'AYUSH treatment'],
        'market_share_percentage': 5.8,
    },
    'niva_bupa_reassure': {
        'plan_id': 'NIVA_REASSURE_2024',
        'plan_name': 'Niva Bupa ReAssure 2.0',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 0.0,
        'annual_limit_inr': 1500000,  # 15 lakh
        'prior_auth_required': True,
        'network_hospitals': 8500,
        'cashless_facility': True,
        'room_rent_limit_inr': None,
        'icu_limit_inr': None,
        'pre_existing_waiting_period_years': 2,
        'disease_waiting_period_days': 30,
        'insurer': 'Niva Bupa (Max Bupa)',
        'premium_estimate_inr_yearly': 15500,
        'website': 'https://www.nivabupa.com/',
        'features': ['Reload benefit', 'Global coverage', 'Mental wellness cover'],
        'market_share_percentage': 4.2,
    },
    'reliance_health_infinity': {
        'plan_id': 'RELIANCE_INFINITY_2024',
        'plan_name': 'Reliance Health Infinity',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 20.0,
        'annual_limit_inr': 600000,  # 6 lakh
        'prior_auth_required': True,
        'network_hospitals': 5000,
        'cashless_facility': True,
        'room_rent_limit_inr': 3500,
        'icu_limit_inr': 7000,
        'pre_existing_waiting_period_years': 4,
        'disease_waiting_period_days': 30,
        'insurer': 'Reliance General Insurance',
        'premium_estimate_inr_yearly': 8500,
        'website': 'https://www.reliancegeneral.co.in/',
        'features': ['Cumulative bonus', 'Pre-hospitalization 60 days', 'Post-hospitalization 180 days'],
        'market_share_percentage': 3.8,
    },
    'aditya_birla_activ_health': {
        'plan_id': 'BIRLA_ACTIVHEALTH_2024',
        'plan_name': 'Aditya Birla Activ Health Platinum',
        'plan_type': 'private',
        'coverage_tier': 'premium',
        'copay_percentage': 0.0,
        'annual_limit_inr': 3000000,  # 30 lakh
        'prior_auth_required': True,
        'network_hospitals': 7500,
        'cashless_facility': True,
        'room_rent_limit_inr': None,
        'icu_limit_inr': None,
        'pre_existing_waiting_period_years': 1,
        'disease_waiting_period_days': 30,
        'insurer': 'Aditya Birla Health Insurance',
        'premium_estimate_inr_yearly': 22000,
        'website': 'https://www.adityabirlacapital.com/',
        'features': ['Wellness rewards up to 100%', 'Cancer care', 'Organ donor cover'],
        'market_share_percentage': 3.5,
    },
    'manipal_cigna_prohealth': {
        'plan_id': 'CIGNA_PROHEALTH_2024',
        'plan_name': 'Manipal Cigna ProHealth Prime',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 10.0,
        'annual_limit_inr': 1000000,  # 10 lakh
        'prior_auth_required': True,
        'network_hospitals': 6000,
        'cashless_facility': True,
        'room_rent_limit_inr': 5000,
        'icu_limit_inr': 10000,
        'pre_existing_waiting_period_years': 3,
        'disease_waiting_period_days': 30,
        'insurer': 'Manipal Cigna',
        'premium_estimate_inr_yearly': 13500,
        'website': 'https://www.manipalcigna.com/',
        'features': ['Shared accommodation discount', 'Preventive health checkup', 'Ambulance cover'],
        'market_share_percentage': 2.8,
    },
    'future_generali_comprehensive': {
        'plan_id': 'FUTURE_COMPREHENSIVE_2024',
        'plan_name': 'Future Generali Comprehensive Health',
        'plan_type': 'private',
        'coverage_tier': 'comprehensive',
        'copay_percentage': 15.0,
        'annual_limit_inr': 800000,  # 8 lakh
        'prior_auth_required': True,
        'network_hospitals': 5500,
        'cashless_facility': True,
        'room_rent_limit_inr': 4000,
        'icu_limit_inr': 8000,
        'pre_existing_waiting_period_years': 3,
        'disease_waiting_period_days': 30,
        'insurer': 'Future Generali',
        'premium_estimate_inr_yearly': 11000,
        'website': 'https://general.futuregenerali.in/',
        'features': ['Restore benefit', 'Day care procedures', 'OPD cover available'],
        'market_share_percentage': 2.5,
    },
}


def create_sample_private_formulary():
    """
    Create sample formulary for private insurance
    
    Private insurers typically cover:
    - All NLEM drugs
    - Branded drugs (within limit)
    - Some high-cost biologics (with prior auth)
    """
    import csv
    import os
    
    output_path = "data/raw/private_insurance_formulary_sample.csv"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Private insurance formulary - comprehensive coverage
    drugs = [
        # NLEM essentials - all private insurers cover these
        {'drug_name': 'Metformin', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Glimepiride', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Insulin Human', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Amlodipine', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Atenolol', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Atorvastatin', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Enalapril', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Lisinopril', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Metoprolol', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Simvastatin', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Aspirin', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Amoxicillin', 'category': 'Antibiotics', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Azithromycin', 'category': 'Antibiotics', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Ciprofloxacin', 'category': 'Antibiotics', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Omeprazole', 'category': 'Gastric', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Ranitidine', 'category': 'Gastric', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Paracetamol', 'category': 'Analgesics', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Diclofenac', 'category': 'Analgesics', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        
        # Newer diabetes drugs - covered with some restrictions
        {'drug_name': 'Sitagliptin', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Vildagliptin', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Empagliflozin', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': False},
        {'drug_name': 'Dapagliflozin', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': False},
        {'drug_name': 'Canagliflozin', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': False},
        
        # Advanced cardiovascular drugs
        {'drug_name': 'Rosuvastatin', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Clopidogrel', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Telmisartan', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Olmesartan', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Ezetimibe', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Rivaroxaban', 'category': 'Cardiovascular', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': False},
        
        # High-cost insulin (require prior authorization)
        {'drug_name': 'Insulin Glargine', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': False},
        {'drug_name': 'Insulin Detemir', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': False},
        {'drug_name': 'Insulin Aspart', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': False},
        {'drug_name': 'Liraglutide', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        {'drug_name': 'Dulaglutide', 'category': 'Diabetes', 'generic_covered': True, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        
        # Cancer drugs - biologics (expensive, require prior auth, sub-limits apply)
        {'drug_name': 'Trastuzumab', 'category': 'Oncology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        {'drug_name': 'Rituximab', 'category': 'Oncology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        {'drug_name': 'Bevacizumab', 'category': 'Oncology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        {'drug_name': 'Pembrolizumab', 'category': 'Oncology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        {'drug_name': 'Nivolumab', 'category': 'Oncology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        
        # Immunology drugs
        {'drug_name': 'Adalimumab', 'category': 'Immunology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        {'drug_name': 'Etanercept', 'category': 'Immunology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        {'drug_name': 'Infliximab', 'category': 'Immunology', 'generic_covered': False, 'branded_covered': True, 'prior_auth': True, 'annual_limit_applicable': True},
        
        # Respiratory drugs
        {'drug_name': 'Salbutamol', 'category': 'Respiratory', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Budesonide', 'category': 'Respiratory', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Montelukast', 'category': 'Respiratory', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        
        # Other common medications
        {'drug_name': 'Levothyroxine', 'category': 'Endocrine', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Pregabalin', 'category': 'Neurological', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Gabapentin', 'category': 'Neurological', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
        {'drug_name': 'Tamsulosin', 'category': 'Urology', 'generic_covered': True, 'branded_covered': True, 'prior_auth': False, 'annual_limit_applicable': False},
    ]
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['drug_name', 'category', 'generic_covered', 'branded_covered', 'prior_auth', 'annual_limit_applicable'])
        writer.writeheader()
        writer.writerows(drugs)
    
    print(f"[OK] Created private insurance formulary: {output_path}")
    print(f"    - Total drugs: {len(drugs)}")
    print(f"    - Biologics (with sub-limits): {sum(1 for d in drugs if d['annual_limit_applicable'])}")
    print(f"    - Requiring prior auth: {sum(1 for d in drugs if d['prior_auth'])}")
    return output_path


def create_private_insurance_plans() -> List[InsurancePlan]:
    """
    Create multiple private insurance plan entities
    
    Returns:
        List of InsurancePlan entities for different private insurers
    """
    print("\n" + "=" * 60)
    print("Private Insurance Plans Ingestion")
    print("=" * 60)
    print()
    
    # Create sample formulary if needed
    csv_path = "data/raw/private_insurance_formulary_sample.csv"
    if not os.path.exists(csv_path):
        csv_path = create_sample_private_formulary()
    
    # Create data source
    data_source = FileBasedInsuranceDataSource(
        file_path=csv_path,
        file_type='csv',
        drug_column='drug_name'
    )
    
    # Create plans for each private insurer
    plans = []
    
    for plan_key, config in PRIVATE_INSURANCE_CONFIGS.items():
        print(f"\n[INFO] Creating plan: {config['plan_name']}...")
        
        pipeline = ConfigurableInsurancePipeline(data_source, config)
        plan = pipeline.load_and_create_plan()
        plans.append(plan)
        
        # Show summary
        summary = pipeline.get_coverage_summary(plan)
        print(f"   - Coverage: Rs.{summary['annual_limit']:,}")
        print(f"   - Copay: {summary['copay']}%")
        print(f"   - Network: {config['network_hospitals']:,} hospitals")
        print(f"   - Premium: ~Rs.{config['premium_estimate_inr_yearly']:,}/year")
    
    return plans


def run_private_insurance_ingestion() -> Tuple[List[InsurancePlan], Dict[str, Any]]:
    """
    Main execution: create all private insurance plans
    
    Returns:
        Tuple of (plans_list, summary_stats)
    """
    plans = create_private_insurance_plans()
    
    # Summary statistics
    print("\n" + "=" * 60)
    print("Private Insurance Summary")
    print("=" * 60)
    
    total_drugs = len(plans[0].formulary_list) if plans else 0
    avg_coverage = sum(p.metadata.get('annual_limit_inr', 0) for p in plans) / len(plans) if plans else 0
    avg_premium = sum(PRIVATE_INSURANCE_CONFIGS[k]['premium_estimate_inr_yearly'] 
                      for k in PRIVATE_INSURANCE_CONFIGS) / len(PRIVATE_INSURANCE_CONFIGS)
    
    print(f"\n>> Overview:")
    print(f"   - Total Insurers: {len(plans)}")
    print(f"   - Drugs per Formulary: {total_drugs}")
    print(f"   - Avg Coverage: Rs.{avg_coverage:,.0f}")
    print(f"   - Avg Premium: Rs.{avg_premium:,.0f}/year")
    print(f"   - Combined Market Share: {sum(PRIVATE_INSURANCE_CONFIGS[k].get('market_share_percentage', 0) for k in PRIVATE_INSURANCE_CONFIGS):.1f}%")
    
    print(f"\n>> Plan Comparison:")
    print(f"{'Insurer':<32} {'Coverage':<12} {'Copay':<8} {'Premium/Yr':<12} {'Network':<10}")
    print("-" * 80)
    
    # Sort by coverage amount
    sorted_plans = sorted(plans, key=lambda p: p.metadata.get('annual_limit_inr', 0), reverse=True)
    
    for plan in sorted_plans:
        insurer = plan.metadata.get('insurer', 'Unknown')
        coverage = plan.metadata.get('annual_limit_inr', 0)
        copay = plan.metadata.get('copay_percentage', 0)
        premium = plan.metadata.get('premium_estimate_inr_yearly', 0)
        network = plan.metadata.get('network_hospitals', 0)
        
        print(f"{insurer:<32} Rs.{coverage/100000:.1f}L{'':<6} {copay}%{'':<5} Rs.{premium:,}{'':<4} {network:,}")
    
    summary = {
        'total_plans': len(plans),
        'total_drugs': total_drugs,
        'average_coverage': avg_coverage,
        'average_premium': avg_premium,
    }
    
    return plans, summary


if __name__ == "__main__":
    plans, summary = run_private_insurance_ingestion()
    
    # Test coverage checks
    print("\n" + "=" * 60)
    print("Sample Coverage Checks Across Private Insurers")
    print("=" * 60)
    
    test_drugs = ['Metformin', 'Sitagliptin', 'Adalimumab']
    
    for drug in test_drugs:
        print(f"\n>> {drug}:")
        for plan in plans[:2]:  # Show first 2 plans
            from phase6_admin_financial.pipelines.base_insurance_pipeline import BaseInsurancePipeline
            
            # Check coverage
            covered = any(drug.lower() in d.lower() for d in plan.formulary_list)
            copay = plan.metadata.get('copay_percentage', 0)
            
            print(f"   {plan.metadata['insurer']:<30} {'Covered' if covered else 'Not Covered':<12} Copay: {copay}%")
    
    print("\n[OK] Private insurance ingestion complete!")
