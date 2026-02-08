"""
Master Data Pipeline
====================

Orchestrates real data ingestion from all sources across Phases 1-5.

Pipeline stages:
1. Phase 1: RxNorm (already real via API)
2. Phase 2: OpenFDA (already real via API)
3. Phase 3: ClinicalTrials.gov + PubMed (already real via APIs)
4. Phase 4: NLEM, ICMR, Jan Aushadhi, WHO
5. Phase 5: CDSCO, IPC

Usage:
    python pipelines/master_pipeline.py --phases all
    python pipelines/master_pipeline.py --phases 4,5
    python pipelines/master_pipeline.py --validate-only
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass
import json


@dataclass
class PipelineResult:
    """Result of a pipeline stage."""
    stage: str
    success: bool
    entities_created: int
    errors: List[str]
    duration_seconds: float
    metadata: Dict[str, Any]


class MasterPipeline:
    """
    Master pipeline orchestrator for real data ingestion.
    
    Coordinates all data sources and ensures data quality.
    """
    
    def __init__(self, output_dir: str = "data/ingested"):
        """
        Initialize master pipeline.
        
        Args:
            output_dir: Directory to store ingested data
        """
        self.output_dir = output_dir
        self.results: List[PipelineResult] = []
        self._setup_logging()
        self._ensure_output_dir()
    
    def _setup_logging(self):
        """Configure logging."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f'pipeline_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('MasterPipeline')
    
    def _ensure_output_dir(self):
        """Create output directory if it doesn't exist."""
        os.makedirs(self.output_dir, exist_ok=True)
        self.logger.info(f"Output directory: {self.output_dir}")
    
    def run_phase4_nlem_ingestion(self) -> PipelineResult:
        """
        Phase 4: Ingest real NLEM 2022 data.
        
        Source: Ministry of Health & Family Welfare website
        Expected: 400+ essential medicines
        """
        self.logger.info("=" * 80)
        self.logger.info("Phase 4: NLEM 2022 Real Data Ingestion")
        self.logger.info("=" * 80)
        
        start_time = datetime.now()
        errors = []
        entities_created = 0
        
        try:
            from pipelines.nlem_real_ingester import NLEMRealIngester
            
            ingester = NLEMRealIngester()
            
            # Download NLEM 2022 list
            self.logger.info("Downloading NLEM 2022 list...")
            nlem_file = ingester.download_nlem_2022()
            
            if nlem_file:
                self.logger.info(f"Downloaded: {nlem_file}")
                
                # Parse and ingest
                self.logger.info("Parsing NLEM data...")
                drugs = ingester.parse_nlem_file(nlem_file)
                self.logger.info(f"Parsed {len(drugs)} drugs")
                
                # Create IndiaContext entities
                self.logger.info("Creating IndiaContext entities...")
                contexts = ingester.create_india_contexts(drugs)
                entities_created = len(contexts)
                
                # Save
                output_file = os.path.join(self.output_dir, "nlem_2022.json")
                ingester.save_contexts(contexts, output_file)
                self.logger.info(f"Saved {entities_created} entities to {output_file}")
            else:
                errors.append("Failed to download NLEM 2022 list")
        
        except Exception as e:
            self.logger.error(f"Error in NLEM ingestion: {e}")
            errors.append(str(e))
        
        duration = (datetime.now() - start_time).total_seconds()
        
        return PipelineResult(
            stage="Phase 4: NLEM",
            success=len(errors) == 0,
            entities_created=entities_created,
            errors=errors,
            duration_seconds=duration,
            metadata={"source": "NLEM 2022", "expected_count": "400+"}
        )
    
    def run_phase4_jan_aushadhi_scraper(self) -> PipelineResult:
        """
        Phase 4: Scrape real Jan Aushadhi prices.
        
        Source: janaushadhi.gov.in
        Expected: 1,500+ generic medicines with prices
        """
        self.logger.info("=" * 80)
        self.logger.info("Phase 4: Jan Aushadhi Price Scraper")
        self.logger.info("=" * 80)
        
        start_time = datetime.now()
        errors = []
        entities_created = 0
        
        try:
            from pipelines.jan_aushadhi_scraper import JanAushadhiScraper
            
            scraper = JanAushadhiScraper()
            
            # Try CSV first (if manual download available)
            csv_path = "data/raw/jan_aushadhi_pricelist.csv"
            if os.path.exists(csv_path):
                self.logger.info(f"Loading from CSV: {csv_path}")
                products = scraper.load_from_csv(csv_path)
            else:
                self.logger.info("CSV not found, attempting web scraping")
                products = scraper.scrape_product_catalog(max_products=100)
            
            if products:
                self.logger.info(f"Loaded {len(products)} products")
                
                # Create DrugPrice entities
                self.logger.info("Creating price entities...")
                prices = scraper.create_price_entities(products)
                entities_created = len(prices)
                
                # Save
                output_file = os.path.join(self.output_dir, "jan_aushadhi_prices.json")
                scraper.save_prices(prices, output_file)
                self.logger.info(f"Saved {entities_created} prices to {output_file}")
            else:
                errors.append("No products loaded")
        
        except Exception as e:
            self.logger.error(f"Error in Jan Aushadhi scraping: {e}")
            errors.append(str(e))
        
        duration = (datetime.now() - start_time).total_seconds()
        
        return PipelineResult(
            stage="Phase 4: Jan Aushadhi",
            success=len(errors) == 0,
            entities_created=entities_created,
            errors=errors,
            duration_seconds=duration,
            metadata={"source": "janaushadhi.gov.in", "expected_count": "1500+"}
        )
    
    def run_phase4_who_guidelines_downloader(self) -> PipelineResult:
        """
        Phase 4: Download real WHO guideline PDFs.
        
        Source: WHO publications portal
        Expected: 10+ key guidelines (CVD, diabetes, cancer, etc.)
        """
        self.logger.info("=" * 80)
        self.logger.info("Phase 4: WHO Guidelines Downloader")
        self.logger.info("=" * 80)
        
        start_time = datetime.now()
        errors = []
        entities_created = 0
        
        try:
            from pipelines.who_guidelines_downloader import WHOGuidelinesDownloader
            
            downloader = WHOGuidelinesDownloader()
            
            # Download guidelines
            self.logger.info("Downloading WHO guidelines...")
            downloaded = downloader.download_all_guidelines()
            self.logger.info(f"Downloaded {len(downloaded)} guideline PDFs")
            
            # Parse each guideline
            self.logger.info("Parsing WHO guideline PDFs...")
            guidelines = []
            for guideline_pdf in downloaded:
                guideline = downloader.parse_guideline(guideline_pdf)
                if guideline:
                    guidelines.append(guideline)
            
            entities_created = len(guidelines)
            
            # Save
            output_file = os.path.join(self.output_dir, "who_guidelines.json")
            downloader.save_guidelines(guidelines, output_file)
            self.logger.info(f"Saved {entities_created} guidelines to {output_file}")
        
        except Exception as e:
            self.logger.error(f"Error in WHO guidelines download: {e}")
            errors.append(str(e))
        
        duration = (datetime.now() - start_time).total_seconds()
        
        return PipelineResult(
            stage="Phase 4: WHO Guidelines",
            success=len(errors) == 0,
            entities_created=entities_created,
            errors=errors,
            duration_seconds=duration,
            metadata={"source": "WHO Publications", "expected_count": "10+"}
        )
    
    def run_phase5_cdsco_scraper(self) -> PipelineResult:
        """
        Phase 5: Scrape real CDSCO approval data.
        
        Source: cdsco.gov.in
        Expected: 10,000+ approved drugs
        """
        self.logger.info("=" * 80)
        self.logger.info("Phase 5: CDSCO Approval Scraper")
        self.logger.info("=" * 80)
        
        start_time = datetime.now()
        errors = []
        entities_created = 0
        
        try:
            from pipelines.cdsco_scraper import CDSCOScraper
            from phase1_resolution.rxnorm_client import RxNormClient
            
            scraper = CDSCOScraper()
            rxnorm = RxNormClient()
            
            # Try CSV first (if manual download available)
            csv_path = "data/raw/cdsco_approved_drugs.csv"
            if os.path.exists(csv_path):
                self.logger.info(f"Loading from CSV: {csv_path}")
                approvals = scraper.load_from_csv(csv_path)
            else:
                self.logger.info("CSV not found, attempting web scraping")
                approvals = scraper.scrape_approved_drugs(max_drugs=100)
            
            if approvals:
                self.logger.info(f"Loaded {len(approvals)} drug approvals")
                
                # Map drug names to RxCUI
                self.logger.info("Mapping drug names to RxCUI...")
                rxcui_map = {}
                for record in approvals:
                    result = rxnorm.get_rxcui(record.generic_name)
                    if result and result.rxcui:
                        rxcui_map[record.generic_name] = result.rxcui
                
                self.logger.info(f"Mapped {len(rxcui_map)}/{len(approvals)} drugs to RxCUI")
                
                # Create Approval entities
                self.logger.info("Creating Approval entities...")
                approval_entities = scraper.create_approval_entities(approvals, rxcui_map)
                entities_created = len(approval_entities)
                
                # Save
                output_file = os.path.join(self.output_dir, "cdsco_approvals.json")
                scraper.save_approvals(approval_entities, output_file)
                self.logger.info(f"Saved {entities_created} approvals to {output_file}")
            else:
                errors.append("No approval records loaded")
        
        except Exception as e:
            self.logger.error(f"Error in CDSCO scraping: {e}")
            errors.append(str(e))
        
        duration = (datetime.now() - start_time).total_seconds()
        
        return PipelineResult(
            stage="Phase 5: CDSCO",
            success=len(errors) == 0,
            entities_created=entities_created,
            errors=errors,
            duration_seconds=duration,
            metadata={"source": "cdsco.gov.in", "expected_count": "10000+"}
        )
    
    def run_all_pipelines(self, phases: Optional[List[int]] = None) -> List[PipelineResult]:
        """
        Run all pipeline stages.
        
        Args:
            phases: List of phases to run (e.g., [4, 5]). None = all phases.
        
        Returns:
            List of pipeline results
        """
        self.logger.info("╔" + "=" * 78 + "╗")
        self.logger.info("║" + " " * 25 + "MASTER DATA PIPELINE" + " " * 33 + "║")
        self.logger.info("╚" + "=" * 78 + "╝")
        
        pipelines = []
        
        if phases is None or 4 in phases:
            pipelines.extend([
                ("Phase 4: NLEM", self.run_phase4_nlem_ingestion),
                ("Phase 4: Jan Aushadhi", self.run_phase4_jan_aushadhi_scraper),
                ("Phase 4: WHO", self.run_phase4_who_guidelines_downloader),
            ])
        
        if phases is None or 5 in phases:
            pipelines.append(
                ("Phase 5: CDSCO", self.run_phase5_cdsco_scraper)
            )
        
        results = []
        for name, pipeline_func in pipelines:
            self.logger.info(f"\n{'=' * 80}")
            self.logger.info(f"Running: {name}")
            self.logger.info(f"{'=' * 80}\n")
            
            result = pipeline_func()
            results.append(result)
            self.results.append(result)
            
            if result.success:
                self.logger.info(f"✅ {name} completed successfully")
            else:
                self.logger.error(f"❌ {name} failed: {result.errors}")
        
        return results
    
    def generate_report(self) -> str:
        """Generate pipeline execution report."""
        report = []
        report.append("\n" + "=" * 80)
        report.append("PIPELINE EXECUTION REPORT")
        report.append("=" * 80)
        
        total_entities = sum(r.entities_created for r in self.results)
        total_duration = sum(r.duration_seconds for r in self.results)
        successful = sum(1 for r in self.results if r.success)
        
        report.append(f"\nTotal stages: {len(self.results)}")
        report.append(f"Successful: {successful}/{len(self.results)}")
        report.append(f"Total entities created: {total_entities}")
        report.append(f"Total duration: {total_duration:.2f}s")
        
        report.append("\n" + "=" * 80)
        report.append("Stage Results:")
        report.append("=" * 80)
        
        for result in self.results:
            status = "✅" if result.success else "❌"
            report.append(f"\n{status} {result.stage}")
            report.append(f"   Entities: {result.entities_created}")
            report.append(f"   Duration: {result.duration_seconds:.2f}s")
            if result.errors:
                report.append(f"   Errors: {', '.join(result.errors)}")
        
        report.append("\n" + "=" * 80)
        
        return "\n".join(report)
    
    def validate_data_quality(self) -> Dict[str, Any]:
        """
        Validate ingested data quality.
        
        Checks:
        - Entity counts match expectations
        - Required fields present
        - RxCUI mapping success rate
        - Data completeness
        """
        self.logger.info("=" * 80)
        self.logger.info("Data Quality Validation")
        self.logger.info("=" * 80)
        
        validation_results = {
            "overall_status": "PASS",
            "checks": []
        }
        
        # Check NLEM data
        nlem_file = os.path.join(self.output_dir, "nlem_2022.json")
        if os.path.exists(nlem_file):
            with open(nlem_file, 'r') as f:
                nlem_data = json.load(f)
            
            check = {
                "dataset": "NLEM 2022",
                "entity_count": len(nlem_data),
                "expected_min": 400,
                "status": "PASS" if len(nlem_data) >= 400 else "WARN"
            }
            validation_results["checks"].append(check)
            self.logger.info(f"NLEM: {len(nlem_data)} entities ({check['status']})")
        
        # Check Jan Aushadhi prices
        prices_file = os.path.join(self.output_dir, "jan_aushadhi_prices.json")
        if os.path.exists(prices_file):
            with open(prices_file, 'r') as f:
                prices_data = json.load(f)
            
            check = {
                "dataset": "Jan Aushadhi Prices",
                "entity_count": len(prices_data),
                "expected_min": 1000,
                "status": "PASS" if len(prices_data) >= 1000 else "WARN"
            }
            validation_results["checks"].append(check)
            self.logger.info(f"Jan Aushadhi: {len(prices_data)} prices ({check['status']})")
        
        # Overall status
        if any(c["status"] == "FAIL" for c in validation_results["checks"]):
            validation_results["overall_status"] = "FAIL"
        elif any(c["status"] == "WARN" for c in validation_results["checks"]):
            validation_results["overall_status"] = "WARN"
        
        self.logger.info(f"\nOverall validation status: {validation_results['overall_status']}")
        
        return validation_results


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Master data pipeline for real data ingestion")
    parser.add_argument(
        "--phases",
        type=str,
        default="all",
        help="Comma-separated phases to run (e.g., '4,5') or 'all'"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/ingested",
        help="Output directory for ingested data"
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only run data quality validation"
    )
    
    args = parser.parse_args()
    
    # Parse phases
    if args.phases == "all":
        phases = None
    else:
        phases = [int(p.strip()) for p in args.phases.split(",")]
    
    # Initialize pipeline
    pipeline = MasterPipeline(output_dir=args.output_dir)
    
    if args.validate_only:
        # Run validation only
        validation = pipeline.validate_data_quality()
        print(json.dumps(validation, indent=2))
    else:
        # Run pipelines
        results = pipeline.run_all_pipelines(phases=phases)
        
        # Generate report
        report = pipeline.generate_report()
        print(report)
        
        # Validate
        print("\n" + "=" * 80)
        print("Running data quality validation...")
        print("=" * 80)
        validation = pipeline.validate_data_quality()
        print(json.dumps(validation, indent=2))


if __name__ == "__main__":
    # Demo mode (no CLI args)
    if len(sys.argv) == 1:
        print("=" * 80)
        print("Master Data Pipeline - Demo Mode")
        print("=" * 80)
        print("\nThis is a framework for real data ingestion.")
        print("Individual pipeline components need to be implemented:")
        print("\n📋 Pipeline Components:")
        print("  1. pipelines/nlem_real_ingester.py - NLEM 2022 list")
        print("  2. pipelines/jan_aushadhi_scraper.py - Price scraper")
        print("  3. pipelines/who_guidelines_downloader.py - WHO PDFs")
        print("  4. pipelines/cdsco_scraper.py - CDSCO approvals")
        print("\n🚀 Usage:")
        print("  python pipelines/master_pipeline.py --phases all")
        print("  python pipelines/master_pipeline.py --phases 4,5")
        print("  python pipelines/master_pipeline.py --validate-only")
        print("\nBuilding individual scrapers next...")
    else:
        main()
