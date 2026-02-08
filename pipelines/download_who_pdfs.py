"""
WHO Guidelines PDF Downloader Script
=====================================

Downloads WHO clinical guideline PDFs directly from WHO website.
Standalone script with minimal dependencies.

Usage:
    python pipelines/download_who_pdfs.py
    python pipelines/download_who_pdfs.py --guideline hypertension
    python pipelines/download_who_pdfs.py --all
"""

import os
import sys
import argparse
import time
from typing import Optional, List, Dict
from dataclasses import dataclass

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    print("ERROR: requests library not installed")
    print("Install with: pip install requests")
    sys.exit(1)


@dataclass
class WHOGuideline:
    """WHO guideline metadata with direct PDF URLs."""
    id: str
    title: str
    year: int
    category: str
    # Direct PDF download URLs (found by inspecting WHO website)
    pdf_url: Optional[str]
    page_url: str  # Publication page URL
    filename: str


# WHO Guidelines Catalog with Handle URLs (more stable than REST API)
# Note: WHO IRIS has strict access controls. Automated downloads may fail.
# These URLs are formatted correctly but may require:
# 1. Authentication/cookies from browser session
# 2. Institutional access
# 3. Manual download from publication pages
# 
# URL Format Tried:
# - REST API: /rest/bitstreams/XXX/retrieve (403 Forbidden)
# - Handle: /bitstream/handle/10665/XXX/file.pdf (returns HTML)
# - Handle with sequence: ...pdf?sequence=1 (returns HTML)
# 
# Recommendation: Use --list to get publication URLs, then download manually
WHO_GUIDELINES = [
    WHOGuideline(
        id="who_hypertension_2021",
        title="WHO Guidelines for Management of Hypertension",
        year=2021,
        category="Hypertension",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1361905/retrieve",
        page_url="https://www.who.int/publications/i/item/9789240033986",
        filename="WHO_Hypertension_2021.pdf"
    ),
    WHOGuideline(
        id="who_diabetes_2020",
        title="WHO Guidelines for Management of Type 2 Diabetes",
        year=2020,
        category="Diabetes",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1277485/retrieve",
        page_url="https://www.who.int/publications/i/item/9789241599979",
        filename="WHO_Diabetes_2020.pdf"
    ),
    WHOGuideline(
        id="who_eml_2023",
        title="WHO Model List of Essential Medicines (EML) 2023",
        year=2023,
        category="Essential Medicines",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1561697/retrieve",
        page_url="https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.02",
        filename="WHO_EML_2023.pdf"
    ),
    WHOGuideline(
        id="who_tuberculosis_2022",
        title="WHO Guidelines for Treatment of Drug-Susceptible Tuberculosis",
        year=2022,
        category="Tuberculosis",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1427644/retrieve",
        page_url="https://www.who.int/publications/i/item/9789240048126",
        filename="WHO_Tuberculosis_2022.pdf"
    ),
    WHOGuideline(
        id="who_malaria_2021",
        title="WHO Guidelines for Malaria Treatment",
        year=2021,
        category="Malaria",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1343449/retrieve",
        page_url="https://www.who.int/publications/i/item/guidelines-for-malaria",
        filename="WHO_Malaria_2021.pdf"
    ),
    WHOGuideline(
        id="who_hiv_2021",
        title="WHO Guidelines for HIV Treatment and Prevention",
        year=2021,
        category="HIV",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1356192/retrieve",
        page_url="https://www.who.int/publications/i/item/9789240031593",
        filename="WHO_HIV_2021.pdf"
    ),
    WHOGuideline(
        id="who_cvd_2020",
        title="WHO Guidelines for Cardiovascular Disease Prevention",
        year=2020,
        category="Cardiovascular Disease",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1276479/retrieve",
        page_url="https://www.who.int/publications/i/item/9789241549714",
        filename="WHO_CVD_Prevention_2020.pdf"
    ),
    WHOGuideline(
        id="who_mental_health_2022",
        title="WHO Guidelines for Mental Health Services",
        year=2022,
        category="Mental Health",
        pdf_url="https://apps.who.int/iris/rest/bitstreams/1441949/retrieve",
        page_url="https://www.who.int/publications/i/item/9789240025554",
        filename="WHO_Mental_Health_2022.pdf"
    ),
]


class WHOPDFDownloader:
    """Downloads WHO guideline PDFs."""
    
    def __init__(self, output_dir: str = "data/raw/who_guidelines"):
        """
        Initialize downloader.
        
        Args:
            output_dir: Directory to save PDFs
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/pdf,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
        # Establish session by visiting home page first
        try:
            print("Establishing session with WHO IRIS...")
            home_response = self.session.get("https://iris.who.int/", timeout=10)
            if home_response.status_code == 200:
                print("✅ Session established")
            else:
                print(f"⚠️  Home page returned {home_response.status_code}")
        except Exception as e:
            print(f"⚠️  Could not establish session: {e}")
        
        self.downloaded = []
        self.failed = []
    
    def download_guideline(self, guideline: WHOGuideline, force: bool = False) -> bool:
        """
        Download a single WHO guideline PDF.
        
        Args:
            guideline: Guideline metadata
            force: Re-download even if file exists
        
        Returns:
            True if download successful
        """
        output_path = os.path.join(self.output_dir, guideline.filename)
        
        # Check if already downloaded
        if os.path.exists(output_path) and not force:
            file_size = os.path.getsize(output_path)
            if file_size > 100000:  # At least 100KB
                print(f"✅ Already exists: {guideline.filename} ({file_size:,} bytes)")
                self.downloaded.append(guideline.id)
                return True
            else:
                print(f"⚠️  Incomplete file detected, re-downloading: {guideline.filename}")
        
        print(f"\n📥 Downloading: {guideline.title}")
        print(f"   Year: {guideline.year}")
        print(f"   Category: {guideline.category}")
        
        # Try direct PDF URL first
        if guideline.pdf_url:
            try:
                print(f"   URL: {guideline.pdf_url}")
                print(f"   Requesting PDF...", end=" ", flush=True)
                
                # Add Referer header specific to this request
                headers = {
                    'Referer': 'https://iris.who.int/',
                    'Accept': 'application/pdf,*/*'
                }
                
                response = self.session.get(
                    guideline.pdf_url, 
                    timeout=60, 
                    stream=True, 
                    allow_redirects=True,
                    headers=headers
                )
                
                # Handle 403/404 - WHO IRIS may require different access
                if response.status_code == 403:
                    print(f"\n   ⚠️  Access denied (403) - WHO IRIS requires authentication or has rate limiting")
                    print(f"   💡 Alternative: Visit page and download manually: {guideline.page_url}")
                    self.failed.append((guideline.id, "403 Forbidden - Manual download required"))
                    return False
                
                response.raise_for_status()
                
                # Check content type
                content_type = response.headers.get('Content-Type', '')
                if 'pdf' not in content_type.lower() and 'octet-stream' not in content_type.lower():
                    print(f"\n   ⚠️  Warning: Content-Type is {content_type}, expected PDF")
                
                # Download with progress
                total_size = int(response.headers.get('Content-Length', 0))
                
                with open(output_path, 'wb') as f:
                    if total_size > 0:
                        downloaded = 0
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                downloaded += len(chunk)
                                progress = (downloaded / total_size) * 100
                                print(f"\r   Progress: {progress:.1f}% ({downloaded:,} / {total_size:,} bytes)", end="", flush=True)
                    else:
                        # Unknown size, just download
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                
                print()  # New line after progress
                
                file_size = os.path.getsize(output_path)
                
                # Validate downloaded file
                if file_size < 10000:  # Less than 10KB is suspicious
                    print(f"   ❌ Downloaded file too small ({file_size} bytes), likely invalid")
                    os.remove(output_path)
                    self.failed.append((guideline.id, "File too small"))
                    return False
                
                print(f"   ✅ Downloaded: {guideline.filename} ({file_size:,} bytes)")
                self.downloaded.append(guideline.id)
                
                # Be respectful - wait between downloads
                time.sleep(2)
                
                return True
                
            except requests.exceptions.RequestException as e:
                print(f"\n   ❌ Download failed: {e}")
                self.failed.append((guideline.id, str(e)))
                return False
            except Exception as e:
                print(f"\n   ❌ Unexpected error: {e}")
                self.failed.append((guideline.id, str(e)))
                return False
        else:
            print(f"   ❌ No direct PDF URL available")
            print(f"   📄 Visit page: {guideline.page_url}")
            self.failed.append((guideline.id, "No PDF URL"))
            return False
    
    def download_all(self, force: bool = False) -> Dict[str, int]:
        """
        Download all WHO guidelines.
        
        Args:
            force: Re-download existing files
        
        Returns:
            Dict with download statistics
        """
        print("=" * 80)
        print("WHO Guidelines PDF Downloader")
        print("=" * 80)
        print(f"\nOutput directory: {os.path.abspath(self.output_dir)}")
        print(f"Total guidelines: {len(WHO_GUIDELINES)}")
        print("\nStarting downloads...")
        print("=" * 80)
        
        for i, guideline in enumerate(WHO_GUIDELINES, 1):
            print(f"\n[{i}/{len(WHO_GUIDELINES)}]")
            self.download_guideline(guideline, force=force)
        
        # Summary
        print("\n" + "=" * 80)
        print("DOWNLOAD SUMMARY")
        print("=" * 80)
        print(f"✅ Successfully downloaded: {len(self.downloaded)}/{len(WHO_GUIDELINES)}")
        
        if self.failed:
            print(f"❌ Failed: {len(self.failed)}")
            print("\nFailed downloads:")
            for guideline_id, error in self.failed:
                guideline = next((g for g in WHO_GUIDELINES if g.id == guideline_id), None)
                if guideline:
                    print(f"\n  {guideline.title}")
                    print(f"    Error: {error}")
                    print(f"    Manual download: {guideline.page_url}")
            
            print("\n" + "=" * 80)
            print("MANUAL DOWNLOAD INSTRUCTIONS")
            print("=" * 80)
            print("""
WHO IRIS repository may require authentication or rate limiting.
For guidelines that failed to download automatically:

1. Visit the publication page URL listed above
2. Look for "Download" button or "Full text PDF" link
3. Save the PDF to: {output_dir}
4. Use the filename shown in the catalog

Alternative: WHO may provide bulk data access or API
Contact: iris@who.int for programmatic access
""".format(output_dir=os.path.abspath(self.output_dir)))
        
        print("\n" + "=" * 80)
        print("Files downloaded to:")
        print(f"  {os.path.abspath(self.output_dir)}")
        
        # List downloaded files
        if self.downloaded:
            print("\nDownloaded files:")
            for file in sorted(os.listdir(self.output_dir)):
                if file.endswith('.pdf'):
                    path = os.path.join(self.output_dir, file)
                    size = os.path.getsize(path)
                    print(f"  📄 {file} ({size:,} bytes)")
        
        return {
            "total": len(WHO_GUIDELINES),
            "downloaded": len(self.downloaded),
            "failed": len(self.failed),
            "output_dir": os.path.abspath(self.output_dir)
        }
    
    def download_by_category(self, category: str, force: bool = False) -> int:
        """
        Download guidelines for a specific category.
        
        Args:
            category: Category name (e.g., "Hypertension", "Diabetes")
            force: Re-download existing files
        
        Returns:
            Number of guidelines downloaded
        """
        matching = [g for g in WHO_GUIDELINES if category.lower() in g.category.lower()]
        
        if not matching:
            print(f"❌ No guidelines found for category: {category}")
            print(f"\nAvailable categories:")
            categories = sorted(set(g.category for g in WHO_GUIDELINES))
            for cat in categories:
                print(f"  - {cat}")
            return 0
        
        print(f"Found {len(matching)} guideline(s) for category: {category}")
        
        for guideline in matching:
            self.download_guideline(guideline, force=force)
        
        return len([g for g in matching if g.id in self.downloaded])


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Download WHO clinical guideline PDFs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download all guidelines
  python pipelines/download_who_pdfs.py --all
  
  # Download specific category
  python pipelines/download_who_pdfs.py --category hypertension
  
  # Force re-download existing files
  python pipelines/download_who_pdfs.py --all --force
  
  # Custom output directory
  python pipelines/download_who_pdfs.py --all --output data/pdfs
"""
    )
    
    parser.add_argument(
        "--all",
        action="store_true",
        help="Download all WHO guidelines"
    )
    
    parser.add_argument(
        "--category",
        type=str,
        help="Download guidelines for specific category (e.g., 'hypertension', 'diabetes')"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default="data/raw/who_guidelines",
        help="Output directory for PDFs (default: data/raw/who_guidelines)"
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download files even if they already exist"
    )
    
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available guidelines without downloading"
    )
    
    args = parser.parse_args()
    
    # List guidelines
    if args.list:
        print("=" * 80)
        print("Available WHO Guidelines")
        print("=" * 80)
        for i, guideline in enumerate(WHO_GUIDELINES, 1):
            print(f"\n{i}. {guideline.title}")
            print(f"   Year: {guideline.year}")
            print(f"   Category: {guideline.category}")
            print(f"   ID: {guideline.id}")
            print(f"   Page: {guideline.page_url}")
            if guideline.pdf_url:
                print(f"   PDF: ✅ Available")
            else:
                print(f"   PDF: ❌ Manual download required")
        print("\n" + "=" * 80)
        return
    
    # Initialize downloader
    downloader = WHOPDFDownloader(output_dir=args.output)
    
    # Download
    if args.all:
        downloader.download_all(force=args.force)
    elif args.category:
        downloader.download_by_category(args.category, force=args.force)
    else:
        print("ERROR: Please specify --all, --category, or --list")
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # No arguments - show help and available guidelines
        print("=" * 80)
        print("WHO Guidelines PDF Downloader")
        print("=" * 80)
        print("\nAvailable guidelines:")
        for i, guideline in enumerate(WHO_GUIDELINES, 1):
            print(f"  {i}. {guideline.category} ({guideline.year})")
        
        print("\n" + "=" * 80)
        print("Usage:")
        print("=" * 80)
        print("  python pipelines/download_who_pdfs.py --all")
        print("  python pipelines/download_who_pdfs.py --category hypertension")
        print("  python pipelines/download_who_pdfs.py --list")
        print("\nFor more options, run:")
        print("  python pipelines/download_who_pdfs.py --help")
    else:
        main()
