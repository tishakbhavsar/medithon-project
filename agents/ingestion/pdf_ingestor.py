"""
PDF Ingestion Service
Ingest PDFs into vector database
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.pdf_parser import PDFParser, ClinicalGuidelinePDFParser
from utils.chunking import SmartChunker
from rag_agent import RAGAgent
from typing import Dict, List, Optional
import hashlib


class PDFIngestor:
    """
    Ingest PDFs into vector database
    Handles clinical guidelines, formularies, and other medical documents
    """
    
    def __init__(self, rag_agent: Optional[RAGAgent] = None):
        """
        Initialize ingestor
        
        Args:
            rag_agent: RAGAgent instance (creates new if not provided)
        """
        self.rag = rag_agent or RAGAgent()
        self.chunker = SmartChunker(chunk_size=500, chunk_overlap=50)
        self.processed_files = set()  # Track processed files to avoid duplicates
    
    def ingest_clinical_guideline(self, pdf_path: str, metadata: Dict = None) -> Dict:
        """
        Ingest a clinical guideline PDF
        
        Args:
            pdf_path: Path to PDF file
            metadata: Additional metadata (source, year, condition, etc.)
            
        Returns:
            Dict with stats about ingestion
        """
        print(f"\n=== Ingesting Clinical Guideline ===")
        print(f"File: {pdf_path}")
        
        # Check if already processed
        file_hash = self._get_file_hash(pdf_path)
        if file_hash in self.processed_files:
            print("Already processed, skipping.")
            return {'status': 'skipped', 'reason': 'already_processed'}
        
        # Parse PDF
        parser = ClinicalGuidelinePDFParser(pdf_path)
        
        # Extract metadata
        pdf_metadata = parser.extract_metadata()
        print(f"Title: {pdf_metadata.get('title', 'Unknown')}")
        print(f"Pages: {pdf_metadata['num_pages']}")
        
        # Extract sections
        sections = parser.extract_by_sections()
        print(f"Sections found: {len(sections)}")
        
        # Prepare base metadata
        base_metadata = metadata or {}
        base_metadata.update({
            'file_name': os.path.basename(pdf_path),
            'file_path': pdf_path,
            'pdf_title': pdf_metadata.get('title', ''),
            'num_pages': pdf_metadata['num_pages'],
            'document_type': 'clinical_guideline',
            'file_hash': file_hash
        })
        
        # Process sections and create chunks
        all_documents = []
        all_ids = []
        all_metadatas = []
        
        for section in sections:
            if not section['content'].strip():
                continue
            
            # Chunk section content
            chunks = self.chunker.chunk(
                section['content'],
                metadata={
                    **base_metadata,
                    'section': section['title'],
                    'page': section['page']
                }
            )
            
            # Prepare for vector DB
            for chunk in chunks:
                doc_id = self._generate_doc_id(pdf_path, section['title'], chunk['metadata']['chunk_index'])
                all_ids.append(doc_id)
                all_documents.append(chunk['text'])
                all_metadatas.append(chunk['metadata'])
        
        # Add to vector DB
        if all_documents:
            print(f"Adding {len(all_documents)} chunks to vector database...")
            self.rag.collections['guidelines'].add(
                documents=all_documents,
                ids=all_ids,
                metadatas=all_metadatas
            )
            print(f"✓ Added {len(all_documents)} chunks")
            
            # Mark as processed
            self.processed_files.add(file_hash)
        else:
            print("⚠ No content extracted")
        
        return {
            'status': 'success',
            'file': os.path.basename(pdf_path),
            'sections': len(sections),
            'chunks': len(all_documents),
            'pages': pdf_metadata['num_pages']
        }
    
    def ingest_formulary_pdf(self, pdf_path: str, insurer_name: str, metadata: Dict = None) -> Dict:
        """
        Ingest insurance formulary PDF
        
        Args:
            pdf_path: Path to formulary PDF
            insurer_name: Name of insurance company
            metadata: Additional metadata
            
        Returns:
            Dict with stats about ingestion
        """
        print(f"\n=== Ingesting Formulary ===")
        print(f"File: {pdf_path}")
        print(f"Insurer: {insurer_name}")
        
        # Check if already processed
        file_hash = self._get_file_hash(pdf_path)
        if file_hash in self.processed_files:
            print("Already processed, skipping.")
            return {'status': 'skipped', 'reason': 'already_processed'}
        
        # Parse PDF
        parser = PDFParser(pdf_path)
        
        # Extract tables (formularies are usually tables)
        tables = parser.extract_tables()
        print(f"Tables found: {len(tables)}")
        
        # Also extract full text for context
        full_text = parser.extract_text()
        
        # Prepare base metadata
        base_metadata = metadata or {}
        base_metadata.update({
            'file_name': os.path.basename(pdf_path),
            'insurer': insurer_name,
            'document_type': 'formulary',
            'file_hash': file_hash
        })
        
        all_documents = []
        all_ids = []
        all_metadatas = []
        
        # Process tables
        for table in tables:
            if not table['data']:
                continue
            
            # Convert table to text
            table_text = self._table_to_text(table)
            
            # Chunk table content
            chunks = self.chunker.chunk(
                table_text,
                metadata={
                    **base_metadata,
                    'page': table['page'],
                    'table_index': table['table_index'],
                    'has_table': True
                }
            )
            
            for chunk in chunks:
                doc_id = self._generate_doc_id(pdf_path, f"table_{table['table_index']}", chunk['metadata']['chunk_index'])
                all_ids.append(doc_id)
                all_documents.append(chunk['text'])
                all_metadatas.append(chunk['metadata'])
        
        # Also chunk full text for context
        text_chunks = self.chunker.chunk(
            full_text,
            metadata={
                **base_metadata,
                'content_type': 'full_text'
            }
        )
        
        for chunk in text_chunks:
            doc_id = self._generate_doc_id(pdf_path, 'full_text', chunk['metadata']['chunk_index'])
            all_ids.append(doc_id)
            all_documents.append(chunk['text'])
            all_metadatas.append(chunk['metadata'])
        
        # Add to vector DB
        if all_documents:
            # Ensure collection exists
            if 'formularies' not in self.rag.collections:
                self.rag.collections['formularies'] = self.rag.client.get_or_create_collection(
                    name="formularies",
                    metadata={"description": "Insurance formulary documents"}
                )
            
            print(f"Adding {len(all_documents)} chunks to vector database...")
            self.rag.collections['formularies'].add(
                documents=all_documents,
                ids=all_ids,
                metadatas=all_metadatas
            )
            print(f"✓ Added {len(all_documents)} chunks")
            
            self.processed_files.add(file_hash)
        else:
            print("⚠ No content extracted")
        
        return {
            'status': 'success',
            'file': os.path.basename(pdf_path),
            'tables': len(tables),
            'chunks': len(all_documents)
        }
    
    def ingest_generic_pdf(self, pdf_path: str, collection_name: str, metadata: Dict = None) -> Dict:
        """
        Ingest any PDF into specified collection
        
        Args:
            pdf_path: Path to PDF
            collection_name: Target collection
            metadata: Additional metadata
            
        Returns:
            Dict with stats
        """
        print(f"\n=== Ingesting PDF ===")
        print(f"File: {pdf_path}")
        print(f"Collection: {collection_name}")
        
        # Check if already processed
        file_hash = self._get_file_hash(pdf_path)
        if file_hash in self.processed_files:
            print("Already processed, skipping.")
            return {'status': 'skipped', 'reason': 'already_processed'}
        
        # Parse PDF
        parser = PDFParser(pdf_path)
        pdf_metadata = parser.extract_metadata()
        
        # Extract text
        text = parser.extract_text()
        print(f"Extracted {len(text)} characters")
        
        # Prepare metadata
        base_metadata = metadata or {}
        base_metadata.update({
            'file_name': os.path.basename(pdf_path),
            'file_path': pdf_path,
            'pdf_title': pdf_metadata.get('title', ''),
            'num_pages': pdf_metadata['num_pages'],
            'file_hash': file_hash
        })
        
        # Chunk text
        chunks = self.chunker.chunk(text, metadata=base_metadata)
        
        # Prepare for vector DB
        all_documents = [c['text'] for c in chunks]
        all_ids = [self._generate_doc_id(pdf_path, 'chunk', c['metadata']['chunk_index']) for c in chunks]
        all_metadatas = [c['metadata'] for c in chunks]
        
        # Ensure collection exists
        if collection_name not in self.rag.collections:
            self.rag.collections[collection_name] = self.rag.client.get_or_create_collection(
                name=collection_name,
                metadata={"description": f"Collection for {collection_name}"}
            )
        
        # Add to vector DB
        if all_documents:
            print(f"Adding {len(all_documents)} chunks to vector database...")
            self.rag.collections[collection_name].add(
                documents=all_documents,
                ids=all_ids,
                metadatas=all_metadatas
            )
            print(f"✓ Added {len(all_documents)} chunks")
            
            self.processed_files.add(file_hash)
        else:
            print("⚠ No content extracted")
        
        return {
            'status': 'success',
            'file': os.path.basename(pdf_path),
            'chunks': len(all_documents),
            'pages': pdf_metadata['num_pages']
        }
    
    def _get_file_hash(self, file_path: str) -> str:
        """Generate hash of file for deduplication"""
        with open(file_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    
    def _generate_doc_id(self, pdf_path: str, section: str, chunk_index: int) -> str:
        """Generate unique document ID"""
        file_name = os.path.basename(pdf_path)
        return f"{file_name}_{section}_{chunk_index}".replace(' ', '_')
    
    def _table_to_text(self, table: Dict) -> str:
        """Convert table to readable text"""
        lines = []
        
        # Add headers
        if table['headers']:
            lines.append(' | '.join(str(h) for h in table['headers']))
            lines.append('-' * 50)
        
        # Add data rows
        for row in table['data']:
            lines.append(' | '.join(str(cell) for cell in row))
        
        return '\n'.join(lines)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Ingest PDFs into vector database")
    parser.add_argument('pdf_path', help='Path to PDF file or directory')
    parser.add_argument('--type', choices=['guideline', 'formulary', 'generic'], 
                       default='guideline', help='Type of document')
    parser.add_argument('--insurer', help='Insurance company name (for formularies)')
    parser.add_argument('--collection', default='guidelines', help='Target collection')
    parser.add_argument('--metadata', help='Additional metadata as JSON string')
    
    args = parser.parse_args()
    
    # Initialize ingestor
    ingestor = PDFIngestor()
    
    # Parse additional metadata if provided
    additional_metadata = {}
    if args.metadata:
        import json
        additional_metadata = json.loads(args.metadata)
    
    # Check if path is directory or file
    if os.path.isdir(args.pdf_path):
        # Process all PDFs in directory
        pdf_files = [f for f in os.listdir(args.pdf_path) if f.lower().endswith('.pdf')]
        print(f"Found {len(pdf_files)} PDF files in {args.pdf_path}")
        
        results = []
        for pdf_file in pdf_files:
            pdf_full_path = os.path.join(args.pdf_path, pdf_file)
            
            if args.type == 'guideline':
                result = ingestor.ingest_clinical_guideline(pdf_full_path, additional_metadata)
            elif args.type == 'formulary':
                insurer = args.insurer or input(f"Enter insurer name for {pdf_file}: ")
                result = ingestor.ingest_formulary_pdf(pdf_full_path, insurer, additional_metadata)
            else:
                result = ingestor.ingest_generic_pdf(pdf_full_path, args.collection, additional_metadata)
            
            results.append(result)
        
        # Summary
        print("\n" + "="*60)
        print("INGESTION SUMMARY")
        print("="*60)
        for result in results:
            print(f"  {result['file']}: {result['status']} - {result.get('chunks', 0)} chunks")
        
    else:
        # Process single PDF
        if args.type == 'guideline':
            result = ingestor.ingest_clinical_guideline(args.pdf_path, additional_metadata)
        elif args.type == 'formulary':
            insurer = args.insurer or input("Enter insurer name: ")
            result = ingestor.ingest_formulary_pdf(args.pdf_path, insurer, additional_metadata)
        else:
            result = ingestor.ingest_generic_pdf(args.pdf_path, args.collection, additional_metadata)
        
        print(f"\n✓ Ingestion complete: {result}")
    
    # Show updated database stats
    print("\n" + "="*60)
    print("VECTOR DATABASE STATISTICS")
    print("="*60)
    stats = ingestor.rag.get_database_stats()
    for collection, count in stats.items():
        if collection != 'total_documents':
            print(f"  {collection.capitalize()}: {count} documents")
    print(f"  TOTAL: {stats['total_documents']} documents")
