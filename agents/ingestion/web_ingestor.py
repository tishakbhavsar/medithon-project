"""
Web Ingestor - Ingest scraped web data into vector database
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ingestion.web_scraper import MedicalWebScraper, CDSCOScraper, JanAushadhiScraper
from utils.chunking import SmartChunker
from rag_agent import RAGAgent
from typing import Dict, List
import json


class WebDataIngestor:
    """
    Ingest scraped web data into vector database
    """
    
    def __init__(self, rag_agent: RAGAgent = None):
        """
        Initialize ingestor
        
        Args:
            rag_agent: RAGAgent instance
        """
        self.rag = rag_agent or RAGAgent()
        self.chunker = SmartChunker(chunk_size=400, chunk_overlap=40)
        
        # Ensure regulatory collection exists
        if 'regulatory' not in self.rag.collections:
            self.rag.collections['regulatory'] = self.rag.client.get_or_create_collection(
                name="regulatory",
                metadata={"description": "Regulatory and pricing information"}
            )
    
    def ingest_cdsco_data(self, cdsco_data: Dict) -> Dict:
        """
        Ingest CDSCO regulatory data
        
        Args:
            cdsco_data: Dict with approvals, schedules, manufacturers
            
        Returns:
            Dict with ingestion stats
        """
        print("\n=== Ingesting CDSCO Data ===")
        
        all_documents = []
        all_ids = []
        all_metadatas = []
        
        # Process drug approvals
        approvals = cdsco_data.get('approvals', [])
        for i, approval in enumerate(approvals):
            if not isinstance(approval, dict):
                continue
            
            # Convert approval to text
            text = self._dict_to_text(approval, "Drug Approval")
            
            if text:
                doc_id = f"cdsco_approval_{i}"
                all_documents.append(text)
                all_ids.append(doc_id)
                all_metadatas.append({
                    'source': 'CDSCO',
                    'type': 'drug_approval',
                    'data_type': 'regulatory'
                })
        
        # Process schedules
        schedules = cdsco_data.get('schedules', {})
        for schedule_type, drugs in schedules.items():
            if drugs:
                text = f"Schedule {schedule_type} Drugs: {', '.join(drugs)}"
                doc_id = f"cdsco_schedule_{schedule_type}"
                all_documents.append(text)
                all_ids.append(doc_id)
                all_metadatas.append({
                    'source': 'CDSCO',
                    'type': 'drug_schedule',
                    'schedule': schedule_type,
                    'data_type': 'regulatory'
                })
        
        # Process manufacturers
        manufacturers = cdsco_data.get('manufacturers', [])
        for i, mfr in enumerate(manufacturers):
            if isinstance(mfr, dict):
                text = self._dict_to_text(mfr, "Manufacturer")
                if text:
                    doc_id = f"cdsco_manufacturer_{i}"
                    all_documents.append(text)
                    all_ids.append(doc_id)
                    all_metadatas.append({
                        'source': 'CDSCO',
                        'type': 'manufacturer',
                        'data_type': 'regulatory'
                    })
        
        # Add to vector DB
        if all_documents:
            print(f"Adding {len(all_documents)} documents to vector database...")
            self.rag.collections['regulatory'].add(
                documents=all_documents,
                ids=all_ids,
                metadatas=all_metadatas
            )
            print(f"✓ Added {len(all_documents)} CDSCO documents")
        
        return {
            'source': 'CDSCO',
            'documents_added': len(all_documents),
            'approvals': len(approvals),
            'schedules': len(schedules),
            'manufacturers': len(manufacturers)
        }
    
    def ingest_jan_aushadhi_data(self, ja_data: Dict) -> Dict:
        """
        Ingest Jan Aushadhi pricing data
        
        Args:
            ja_data: Dict with prices and stores
            
        Returns:
            Dict with ingestion stats
        """
        print("\n=== Ingesting Jan Aushadhi Data ===")
        
        all_documents = []
        all_ids = []
        all_metadatas = []
        
        # Ensure pricing collection exists
        if 'pricing' not in self.rag.collections:
            self.rag.collections['pricing'] = self.rag.client.get_or_create_collection(
                name="pricing",
                metadata={"description": "Drug pricing information"}
            )
        
        # Process prices
        prices = ja_data.get('prices', [])
        for i, price_info in enumerate(prices):
            if isinstance(price_info, dict):
                text = self._dict_to_text(price_info, "Jan Aushadhi Price")
                if text:
                    doc_id = f"ja_price_{i}"
                    all_documents.append(text)
                    all_ids.append(doc_id)
                    all_metadatas.append({
                        'source': 'Jan Aushadhi',
                        'type': 'pricing',
                        'data_type': 'pricing'
                    })
        
        # Process stores
        stores = ja_data.get('stores', [])
        for i, store in enumerate(stores):
            if isinstance(store, dict):
                text = self._dict_to_text(store, "Jan Aushadhi Kendra")
                if text:
                    doc_id = f"ja_store_{i}"
                    all_documents.append(text)
                    all_ids.append(doc_id)
                    all_metadatas.append({
                        'source': 'Jan Aushadhi',
                        'type': 'store_location',
                        'data_type': 'location'
                    })
        
        # Add to vector DB
        if all_documents:
            print(f"Adding {len(all_documents)} documents to vector database...")
            # Pricing goes to pricing collection, stores to regulatory
            pricing_docs = [d for d, m in zip(all_documents, all_metadatas) if m['type'] == 'pricing']
            pricing_ids = [i for i, m in zip(all_ids, all_metadatas) if m['type'] == 'pricing']
            pricing_meta = [m for m in all_metadatas if m['type'] == 'pricing']
            
            if pricing_docs:
                self.rag.collections['pricing'].add(
                    documents=pricing_docs,
                    ids=pricing_ids,
                    metadatas=pricing_meta
                )
            
            store_docs = [d for d, m in zip(all_documents, all_metadatas) if m['type'] == 'store_location']
            store_ids = [i for i, m in zip(all_ids, all_metadatas) if m['type'] == 'store_location']
            store_meta = [m for m in all_metadatas if m['type'] == 'store_location']
            
            if store_docs:
                self.rag.collections['regulatory'].add(
                    documents=store_docs,
                    ids=store_ids,
                    metadatas=store_meta
                )
            
            print(f"✓ Added {len(all_documents)} Jan Aushadhi documents")
        
        return {
            'source': 'Jan Aushadhi',
            'documents_added': len(all_documents),
            'prices': len(prices),
            'stores': len(stores)
        }
    
    def ingest_scraped_data(self, results_file: str) -> Dict:
        """
        Ingest all scraped data from JSON file
        
        Args:
            results_file: Path to scraping results JSON
            
        Returns:
            Dict with overall stats
        """
        print(f"\n{'='*70}")
        print("  WEB DATA INGESTION")
        print('='*70)
        
        # Load scraped data
        with open(results_file, 'r', encoding='utf-8') as f:
            results = json.load(f)
        
        stats = {}
        
        # Ingest CDSCO data
        if 'cdsco' in results:
            stats['cdsco'] = self.ingest_cdsco_data(results['cdsco'])
        
        # Ingest Jan Aushadhi data
        if 'jan_aushadhi' in results:
            stats['jan_aushadhi'] = self.ingest_jan_aushadhi_data(results['jan_aushadhi'])
        
        # Display summary
        print(f"\n{'='*70}")
        print("INGESTION SUMMARY")
        print('='*70)
        
        total_docs = 0
        for source, source_stats in stats.items():
            print(f"\n{source.upper()}:")
            print(f"  Documents added: {source_stats['documents_added']}")
            total_docs += source_stats['documents_added']
            for key, value in source_stats.items():
                if key != 'documents_added' and key != 'source':
                    print(f"  {key}: {value}")
        
        print(f"\nTOTAL DOCUMENTS ADDED: {total_docs}")
        
        # Show updated database stats
        print(f"\n{'='*70}")
        print("VECTOR DATABASE STATISTICS")
        print('='*70)
        db_stats = self.rag.get_database_stats()
        for collection, count in db_stats.items():
            if collection != 'total_documents':
                print(f"  {collection.capitalize()}: {count} documents")
        print(f"  TOTAL: {db_stats['total_documents']} documents")
        
        return stats
    
    def _dict_to_text(self, data: Dict, prefix: str = "") -> str:
        """Convert dictionary to readable text"""
        parts = []
        if prefix:
            parts.append(prefix)
        
        for key, value in data.items():
            if value:
                key_formatted = key.replace('_', ' ').title()
                parts.append(f"{key_formatted}: {value}")
        
        return " | ".join(parts)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Ingest scraped web data")
    parser.add_argument('--scrape', action='store_true', help='Scrape data first')
    parser.add_argument('--file', help='JSON file with scraped data')
    parser.add_argument('--source', choices=['all', 'cdsco', 'janaushadhi'], 
                       default='all', help='Data source')
    
    args = parser.parse_args()
    
    ingestor = WebDataIngestor()
    
    if args.scrape:
        # Scrape data first
        print("Scraping web data...")
        scraper = MedicalWebScraper()
        results = scraper.scrape_all_sources()
        
        # Find the latest results file
        results_dir = 'data/scraped'
        files = [f for f in os.listdir(results_dir) if f.startswith('scraping_results_')]
        if files:
            latest_file = os.path.join(results_dir, sorted(files)[-1])
            print(f"\nUsing scraped data from: {latest_file}")
            stats = ingestor.ingest_scraped_data(latest_file)
    
    elif args.file:
        # Ingest from specified file
        stats = ingestor.ingest_scraped_data(args.file)
    
    else:
        print("Error: Either use --scrape or specify --file with scraped data JSON")
        print("Example: python web_ingestor.py --scrape")
        print("         python web_ingestor.py --file data/scraped/scraping_results_123456.json")
