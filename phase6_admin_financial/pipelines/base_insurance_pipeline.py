"""
Base Insurance Pipeline - Abstract framework for any insurance scheme ingestion

Provides reusable infrastructure for:
- Government schemes (CGHS, PM-JAY, ESI, etc.)
- Private insurance companies
- Corporate group policies
- State-specific schemes
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any, Tuple
from datetime import datetime
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from ontology.entities import InsurancePlan


class BaseInsuranceDataSource(ABC):
    """Abstract data source adapter for insurance formularies"""
    
    @abstractmethod
    def fetch_formulary(self) -> List[Dict[str, Any]]:
        """
        Fetch formulary data from source (API, file, scraper, etc.)
        
        Returns:
            List of drug dictionaries with at minimum:
            - drug_name: str
            - coverage: bool
            - Optional: copay_percentage, restrictions, etc.
        """
        pass
    
    @abstractmethod
    def get_source_metadata(self) -> Dict[str, Any]:
        """Return metadata about the data source"""
        pass


class BaseInsurancePipeline(ABC):
    """Abstract pipeline for creating insurance plan entities"""
    
    def __init__(self, data_source: BaseInsuranceDataSource):
        self.data_source = data_source
        self.created_plans: List[InsurancePlan] = []
    
    @abstractmethod
    def create_insurance_plan(self, formulary: List[Dict]) -> InsurancePlan:
        """
        Create InsurancePlan entity from formulary data
        
        Args:
            formulary: List of covered drugs
            
        Returns:
            InsurancePlan entity
        """
        pass
    
    def load_and_create_plan(self) -> InsurancePlan:
        """
        Main pipeline execution: load data and create plan
        
        Returns:
            Created InsurancePlan entity
        """
        print(f"[INFO] Loading formulary from {self.data_source.__class__.__name__}...")
        formulary = self.data_source.fetch_formulary()
        
        print(f"[OK] Loaded {len(formulary)} drugs")
        
        plan = self.create_insurance_plan(formulary)
        self.created_plans.append(plan)
        
        print(f"[OK] Created insurance plan: {plan.plan_id}")
        return plan
    
    def get_coverage_summary(self, plan: InsurancePlan) -> Dict[str, Any]:
        """Get summary statistics for insurance plan"""
        return {
            'plan_id': plan.plan_id,
            'plan_name': plan.plan_name,
            'plan_type': plan.plan_type,
            'coverage_tier': plan.coverage_tier,
            'total_drugs': len(plan.formulary_list),
            'copay': plan.metadata.get('copay_percentage', 0),
            'annual_limit': plan.metadata.get('annual_limit_inr'),
            'prior_auth_required': plan.metadata.get('prior_auth_required', False),
        }
    
    def check_drug_coverage(
        self, 
        drug_name: str, 
        plan: InsurancePlan
    ) -> Dict[str, Any]:
        """
        Check if a drug is covered by this insurance plan
        
        Args:
            drug_name: INN name of drug
            plan: InsurancePlan to check
            
        Returns:
            Coverage details dictionary
        """
        # Normalize drug name
        drug_name_lower = drug_name.lower()
        
        # Check formulary
        covered = any(
            drug_name_lower in drug.lower() 
            for drug in plan.formulary_list
        )
        
        result = {
            'plan_id': plan.plan_id,
            'plan_name': plan.plan_name,
            'drug_name': drug_name,
            'covered': covered,
            'copay_percentage': plan.metadata.get('copay_percentage', 0),
            'prior_auth_required': plan.metadata.get('prior_auth_required', False),
        }
        
        # Add annual limit if exists
        annual_limit = plan.metadata.get('annual_limit_inr')
        if annual_limit:
            result['annual_limit_inr'] = annual_limit
        
        return result


class FileBasedInsuranceDataSource(BaseInsuranceDataSource):
    """Data source adapter for CSV/JSON files"""
    
    def __init__(
        self, 
        file_path: str, 
        file_type: str = 'csv',
        drug_column: str = 'drug_name'
    ):
        self.file_path = file_path
        self.file_type = file_type
        self.drug_column = drug_column
    
    def fetch_formulary(self) -> List[Dict[str, Any]]:
        """Load formulary from file"""
        import csv
        import json
        
        if self.file_type == 'csv':
            with open(self.file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                return list(reader)
        
        elif self.file_type == 'json':
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        else:
            raise ValueError(f"Unsupported file type: {self.file_type}")
    
    def get_source_metadata(self) -> Dict[str, Any]:
        return {
            'source_type': 'file',
            'file_path': self.file_path,
            'file_type': self.file_type,
        }


class APIBasedInsuranceDataSource(BaseInsuranceDataSource):
    """Data source adapter for REST APIs"""
    
    def __init__(self, api_url: str, api_key: Optional[str] = None):
        self.api_url = api_url
        self.api_key = api_key
    
    def fetch_formulary(self) -> List[Dict[str, Any]]:
        """Fetch formulary from API"""
        import requests
        
        headers = {}
        if self.api_key:
            headers['Authorization'] = f"Bearer {self.api_key}"
        
        response = requests.get(self.api_url, headers=headers)
        response.raise_for_status()
        
        return response.json()
    
    def get_source_metadata(self) -> Dict[str, Any]:
        return {
            'source_type': 'api',
            'api_url': self.api_url,
        }


class ScraperBasedInsuranceDataSource(BaseInsuranceDataSource):
    """Data source adapter for web scrapers"""
    
    def __init__(self, scraper_class, **scraper_kwargs):
        self.scraper_class = scraper_class
        self.scraper_kwargs = scraper_kwargs
        self.scraper = None
    
    def fetch_formulary(self) -> List[Dict[str, Any]]:
        """Fetch formulary using web scraper"""
        self.scraper = self.scraper_class(**self.scraper_kwargs)
        return self.scraper.scrape()
    
    def get_source_metadata(self) -> Dict[str, Any]:
        return {
            'source_type': 'scraper',
            'scraper_class': self.scraper_class.__name__,
        }


# Example configuration-driven pipeline
class ConfigurableInsurancePipeline(BaseInsurancePipeline):
    """
    Configuration-driven insurance pipeline
    
    Usage:
        config = {
            'plan_id': 'CUSTOM_2024',
            'plan_name': 'Custom Insurance Scheme',
            'plan_type': 'government',
            'coverage_tier': 'basic',
            'copay_percentage': 10.0,
            'annual_limit_inr': 300000,
        }
        
        pipeline = ConfigurableInsurancePipeline(data_source, config)
        plan = pipeline.load_and_create_plan()
    """
    
    def __init__(self, data_source: BaseInsuranceDataSource, config: Dict[str, Any]):
        super().__init__(data_source)
        self.config = config
    
    def create_insurance_plan(self, formulary: List[Dict]) -> InsurancePlan:
        """Create plan from configuration"""
        
        # Extract drug names from formulary
        drug_names = []
        for item in formulary:
            # Try common field names
            for field in ['drug_name', 'inn_name', 'generic_name', 'name']:
                if field in item:
                    drug_names.append(item[field])
                    break
        
        # Create plan with config
        plan = InsurancePlan(
            plan_id=self.config['plan_id'],
            plan_name=self.config['plan_name'],
            plan_type=self.config['plan_type'],
            coverage_tier=self.config.get('coverage_tier', 'basic'),
            formulary_list=drug_names,
            metadata={
                'created_date': datetime.now().isoformat(),
                'data_source': self.data_source.get_source_metadata(),
                **{k: v for k, v in self.config.items() 
                   if k not in ['plan_id', 'plan_name', 'plan_type', 'coverage_tier']}
            }
        )
        
        return plan


if __name__ == "__main__":
    print("Base Insurance Pipeline Framework")
    print("=" * 60)
    print()
    print("This is an abstract framework. Use concrete implementations:")
    print("  - ESI Pipeline (esi_ingestion.py)")
    print("  - Private Insurance Pipeline (private_insurance_ingestion.py)")
    print("  - Or create custom pipelines using ConfigurableInsurancePipeline")
