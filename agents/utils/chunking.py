"""
Text Chunking Utilities
Intelligent text segmentation for embedding
"""

from typing import List, Dict
import re


class TextChunker:
    """
    Intelligent text chunking for RAG
    Preserves semantic boundaries (sentences, paragraphs, sections)
    """
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        """
        Initialize chunker
        
        Args:
            chunk_size: Target chunk size in tokens (approximate)
            chunk_overlap: Overlap between chunks in tokens
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def chunk_by_sentences(self, text: str) -> List[str]:
        """
        Chunk text by sentences, respecting chunk_size
        
        Args:
            text: Input text
            
        Returns:
            List of text chunks
        """
        # Split into sentences
        sentences = self._split_sentences(text)
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence.split())
            
            # If adding this sentence exceeds chunk size, save current chunk
            if current_length + sentence_length > self.chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                
                # Keep overlap sentences
                overlap_sentences = []
                overlap_length = 0
                for s in reversed(current_chunk):
                    s_len = len(s.split())
                    if overlap_length + s_len <= self.chunk_overlap:
                        overlap_sentences.insert(0, s)
                        overlap_length += s_len
                    else:
                        break
                
                current_chunk = overlap_sentences
                current_length = overlap_length
            
            current_chunk.append(sentence)
            current_length += sentence_length
        
        # Add final chunk
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        return chunks
    
    def chunk_by_paragraphs(self, text: str) -> List[str]:
        """
        Chunk text by paragraphs, respecting chunk_size
        
        Args:
            text: Input text
            
        Returns:
            List of text chunks
        """
        # Split by double newlines (paragraphs)
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for para in paragraphs:
            para_length = len(para.split())
            
            # If paragraph alone exceeds chunk size, split by sentences
            if para_length > self.chunk_size:
                if current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = []
                    current_length = 0
                
                # Split large paragraph into sentences
                sentence_chunks = self.chunk_by_sentences(para)
                chunks.extend(sentence_chunks)
                continue
            
            # If adding paragraph exceeds chunk size, save current chunk
            if current_length + para_length > self.chunk_size and current_chunk:
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_length = para_length
            else:
                current_chunk.append(para)
                current_length += para_length
        
        # Add final chunk
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))
        
        return chunks
    
    def chunk_by_sections(self, text: str, section_pattern: str = r'^#+\s+(.+)$') -> List[Dict]:
        """
        Chunk text by sections (markdown headers or custom pattern)
        
        Args:
            text: Input text
            section_pattern: Regex pattern for section headers
            
        Returns:
            List of dicts with 'section', 'content', 'chunks'
        """
        lines = text.split('\n')
        sections = []
        current_section = None
        current_content = []
        
        for line in lines:
            # Check if line is a section header
            match = re.match(section_pattern, line, re.MULTILINE)
            if match:
                # Save previous section
                if current_section:
                    content_text = '\n'.join(current_content).strip()
                    if content_text:
                        sections.append({
                            'section': current_section,
                            'content': content_text,
                            'chunks': self.chunk_by_paragraphs(content_text)
                        })
                
                # Start new section
                current_section = match.group(1).strip()
                current_content = []
            else:
                current_content.append(line)
        
        # Add final section
        if current_section:
            content_text = '\n'.join(current_content).strip()
            if content_text:
                sections.append({
                    'section': current_section,
                    'content': content_text,
                    'chunks': self.chunk_by_paragraphs(content_text)
                })
        
        return sections
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences
        Handles common abbreviations
        """
        # Common abbreviations that don't end sentences
        abbreviations = ['Dr', 'Mr', 'Mrs', 'Ms', 'Prof', 'Sr', 'Jr', 'vs', 'etc', 'i.e', 'e.g']
        
        # Protect abbreviations
        protected_text = text
        for abbr in abbreviations:
            protected_text = protected_text.replace(f'{abbr}.', f'{abbr}<PERIOD>')
        
        # Split on sentence endings
        sentences = re.split(r'[.!?]+\s+', protected_text)
        
        # Restore periods
        sentences = [s.replace('<PERIOD>', '.').strip() for s in sentences if s.strip()]
        
        return sentences
    
    def get_chunk_stats(self, chunks: List[str]) -> Dict:
        """Get statistics about chunks"""
        return {
            'num_chunks': len(chunks),
            'avg_length': sum(len(c.split()) for c in chunks) / len(chunks) if chunks else 0,
            'min_length': min(len(c.split()) for c in chunks) if chunks else 0,
            'max_length': max(len(c.split()) for c in chunks) if chunks else 0,
            'total_tokens': sum(len(c.split()) for c in chunks)
        }


class SmartChunker(TextChunker):
    """
    Smart chunker that chooses best strategy based on content
    """
    
    def chunk(self, text: str, metadata: Dict = None) -> List[Dict]:
        """
        Intelligently chunk text based on structure
        
        Args:
            text: Input text
            metadata: Optional metadata to include in chunks
            
        Returns:
            List of chunk dicts with text and metadata
        """
        # Try to detect structure
        has_sections = bool(re.search(r'^#+\s+', text, re.MULTILINE))
        has_paragraphs = '\n\n' in text
        
        # Choose chunking strategy
        if has_sections:
            # Chunk by sections
            sections = self.chunk_by_sections(text)
            chunks = []
            for section in sections:
                for i, chunk_text in enumerate(section['chunks']):
                    chunk_meta = metadata.copy() if metadata else {}
                    chunk_meta.update({
                        'section': section['section'],
                        'chunk_index': i,
                        'total_chunks': len(section['chunks'])
                    })
                    chunks.append({
                        'text': chunk_text,
                        'metadata': chunk_meta
                    })
            return chunks
        
        elif has_paragraphs:
            # Chunk by paragraphs
            chunk_texts = self.chunk_by_paragraphs(text)
        else:
            # Chunk by sentences
            chunk_texts = self.chunk_by_sentences(text)
        
        # Format as dicts
        chunks = []
        for i, chunk_text in enumerate(chunk_texts):
            chunk_meta = metadata.copy() if metadata else {}
            chunk_meta.update({
                'chunk_index': i,
                'total_chunks': len(chunk_texts)
            })
            chunks.append({
                'text': chunk_text,
                'metadata': chunk_meta
            })
        
        return chunks


if __name__ == "__main__":
    # Test chunking
    sample_text = """
    ## Introduction
    
    Diabetes mellitus is a chronic metabolic disorder characterized by hyperglycemia. 
    Type 2 diabetes accounts for 90-95% of all diabetes cases.
    
    ## Treatment Guidelines
    
    First-line therapy for Type 2 diabetes is metformin. It reduces hepatic glucose 
    production and improves insulin sensitivity. The typical starting dose is 500mg 
    twice daily with meals.
    
    Second-line agents include sulfonylureas, DPP-4 inhibitors, and SGLT2 inhibitors.
    The choice depends on patient factors including BMI, cardiovascular risk, and 
    renal function.
    
    ## Monitoring
    
    HbA1c should be checked every 3 months. Target HbA1c is typically <7% for most 
    patients. Blood pressure and lipids should also be monitored regularly.
    """
    
    chunker = SmartChunker(chunk_size=100, chunk_overlap=20)
    
    print("=== Testing Smart Chunker ===\n")
    
    chunks = chunker.chunk(sample_text, metadata={'source': 'test', 'type': 'guideline'})
    
    print(f"Generated {len(chunks)} chunks:\n")
    for i, chunk in enumerate(chunks, 1):
        print(f"Chunk {i} (Section: {chunk['metadata'].get('section', 'N/A')}):")
        print(f"  Length: {len(chunk['text'].split())} words")
        print(f"  Text: {chunk['text'][:100]}...")
        print()
    
    stats = chunker.get_chunk_stats([c['text'] for c in chunks])
    print(f"Statistics: {stats}")
