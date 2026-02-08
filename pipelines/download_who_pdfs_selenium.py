#!/usr/bin/env python3
"""
WHO PDF Downloader - Selenium Version
Automates downloading WHO clinical guideline PDFs using browser automation.
Bypasses API restrictions by simulating real browser interaction.

This script is designed to be scalable for larger datasets and can be
extended to download hundreds of WHO publications.

Usage:
    python download_who_pdfs_selenium.py --all
    python download_who_pdfs_selenium.py --category "Diabetes"
    python download_who_pdfs_selenium.py --list
    python download_who_pdfs_selenium.py --id who_diabetes_2020
    python download_who_pdfs_selenium.py --all --force

Requirements:
    pip install selenium webdriver-manager
"""

import argparse
import time
import os
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

@dataclass
class WHOGuideline:
    """Represents a WHO clinical guideline with download metadata."""
    id: str
    title: str
    year: int
    category: str
    page_url: str  # Publication page where download link is located
    filename: str
    expected_pdf_link_text: Optional[str] = None  # Text on the download button/link

# Catalog of WHO guidelines to download
# This can be easily expanded to hundreds of publications
WHO_GUIDELINES = [
    WHOGuideline(
        id="who_hypertension_2021",
        title="WHO Guidelines for Pharmacological Treatment of Hypertension",
        year=2021,
        category="Hypertension",
        page_url="https://www.who.int/publications/i/item/9789240033986",
        filename="WHO_Hypertension_2021.pdf",
        expected_pdf_link_text="Download"
    ),
    WHOGuideline(
        id="who_diabetes_2020",
        title="WHO Guidelines for Management of Type 2 Diabetes",
        year=2020,
        category="Diabetes",
        page_url="https://www.who.int/publications/i/item/9789241599979",
        filename="WHO_Diabetes_2020.pdf",
        expected_pdf_link_text="Download"
    ),
    WHOGuideline(
        id="who_eml_2023",
        title="WHO Model List of Essential Medicines (EML) 2023",
        year=2023,
        category="Essential Medicines",
        page_url="https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.02",
        filename="WHO_EML_2023.pdf",
        expected_pdf_link_text="Download"
    ),
    WHOGuideline(
        id="who_tuberculosis_2022",
        title="WHO Guidelines for Treatment of Drug-Susceptible Tuberculosis",
        year=2022,
        category="Tuberculosis",
        page_url="https://www.who.int/publications/i/item/9789240048126",
        filename="WHO_Tuberculosis_2022.pdf",
        expected_pdf_link_text="Download"
    ),
    WHOGuideline(
        id="who_malaria_2021",
        title="WHO Guidelines for Malaria Treatment",
        year=2021,
        category="Malaria",
        page_url="https://www.who.int/publications/i/item/guidelines-for-malaria",
        filename="WHO_Malaria_2021.pdf",
        expected_pdf_link_text="Download"
    ),
    WHOGuideline(
        id="who_hiv_2021",
        title="WHO Guidelines for HIV Treatment and Prevention",
        year=2021,
        category="HIV",
        page_url="https://www.who.int/publications/i/item/9789240031593",
        filename="WHO_HIV_2021.pdf",
        expected_pdf_link_text="Download"
    ),
    WHOGuideline(
        id="who_cvd_2020",
        title="WHO Guidelines for Cardiovascular Disease Prevention",
        year=2020,
        category="Cardiovascular Disease",
        page_url="https://www.who.int/publications/i/item/9789241549714",
        filename="WHO_CVD_Prevention_2020.pdf",
        expected_pdf_link_text="Download"
    ),
    WHOGuideline(
        id="who_mental_health_2022",
        title="WHO Guidelines for Mental Health Services",
        year=2022,
        category="Mental Health",
        page_url="https://www.who.int/publications/i/item/9789240025554",
        filename="WHO_Mental_Health_2022.pdf",
        expected_pdf_link_text="Download"
    ),
]


class WHOSeleniumDownloader:
    """Downloads WHO PDFs using Selenium browser automation."""
    
    def __init__(self, output_dir: str = "data/clinical_guidelines/who"):
        """Initialize the downloader with output directory."""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup download directory for Chrome
        self.download_dir = self.output_dir.absolute()
        
        self.driver = None
        self.wait = None
        
    def setup_driver(self):
        """Setup Chrome WebDriver with appropriate options for PDF downloads."""
        print("🔧 Setting up Chrome WebDriver...")
        
        chrome_options = ChromeOptions()
        
        # Configure automatic PDF downloads (no prompts)
        prefs = {
            "download.default_directory": str(self.download_dir),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "plugins.always_open_pdf_externally": True,  # Don't open PDF in browser
            "plugins.plugins_disabled": ["Chrome PDF Viewer"],
            "profile.default_content_settings.popups": 0,
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        # Additional options for stability
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Optional: Run in headless mode (uncomment for background execution)
        # chrome_options.add_argument("--headless")
        
        try:
            # Use webdriver-manager to automatically download and manage chromedriver
            service = ChromeService(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, 20)
            
            # Maximize window for better element visibility
            self.driver.maximize_window()
            
            print("✅ Chrome WebDriver ready")
            return True
            
        except Exception as e:
            print(f"❌ Failed to setup WebDriver: {e}")
            print("💡 Make sure Chrome browser is installed")
            print("💡 Install requirements: pip install selenium webdriver-manager")
            return False
    
    def download_guideline(self, guideline: WHOGuideline, force: bool = False) -> bool:
        """
        Download a single WHO guideline PDF.
        
        Args:
            guideline: WHOGuideline object with metadata
            force: If True, re-download even if file exists
            
        Returns:
            True if download successful, False otherwise
        """
        output_path = self.output_dir / guideline.filename
        
        # Check if file already exists
        if output_path.exists() and not force:
            print(f"⏭️  Skipping {guideline.filename} (already exists)")
            return True
        
        print(f"\n📥 Downloading: {guideline.title}")
        print(f"   Year: {guideline.year}")
        print(f"   Category: {guideline.category}")
        print(f"   Page: {guideline.page_url}")
        
        try:
            # Navigate to publication page
            print("   🌐 Loading publication page...")
            self.driver.get(guideline.page_url)
            
            # Wait for page to load
            time.sleep(2)
            
            # Find and click the download link
            # WHO pages typically have various link formats, we'll try multiple strategies
            download_clicked = False
            
            # Strategy 1: Look for links containing "Download" or "PDF"
            try:
                download_link = self.wait.until(
                    EC.presence_of_element_located((By.PARTIAL_LINK_TEXT, "Download"))
                )
                print("   🔍 Found download link (text match)")
                download_link.click()
                download_clicked = True
            except (TimeoutException, NoSuchElementException):
                pass
            
            # Strategy 2: Look for PDF links by href
            if not download_clicked:
                try:
                    pdf_links = self.driver.find_elements(By.XPATH, "//a[contains(@href, '.pdf')]")
                    if pdf_links:
                        print(f"   🔍 Found {len(pdf_links)} PDF link(s)")
                        # Click the first PDF link
                        pdf_links[0].click()
                        download_clicked = True
                except Exception:
                    pass
            
            # Strategy 3: Look for buttons with download-related classes
            if not download_clicked:
                try:
                    download_buttons = self.driver.find_elements(
                        By.XPATH, 
                        "//button[contains(@class, 'download') or contains(@class, 'Download')]"
                    )
                    if download_buttons:
                        print("   🔍 Found download button")
                        download_buttons[0].click()
                        download_clicked = True
                except Exception:
                    pass
            
            # Strategy 4: Look for any link to iris.who.int with PDF
            if not download_clicked:
                try:
                    iris_links = self.driver.find_elements(
                        By.XPATH,
                        "//a[contains(@href, 'iris.who.int') and contains(@href, '.pdf')]"
                    )
                    if iris_links:
                        print(f"   🔍 Found IRIS PDF link")
                        iris_links[0].click()
                        download_clicked = True
                except Exception:
                    pass
            
            if not download_clicked:
                print("   ❌ Could not find download link on page")
                print("   💡 Try visiting page manually to inspect download mechanism")
                return False
            
            print("   ⏳ Download initiated, waiting for completion...")
            
            # Wait for download to complete
            # WHO typically names files by ISBN, not our custom filename
            max_wait = 60  # Maximum 60 seconds
            elapsed = 0
            download_found = False
            
            while elapsed < max_wait:
                # Check if our expected file exists
                if output_path.exists() and output_path.stat().st_size > 10_000:
                    print(f"   ✅ Downloaded: {guideline.filename} ({output_path.stat().st_size:,} bytes)")
                    return True
                
                # Check for .crdownload file (download in progress)
                crdownload_files = list(self.download_dir.glob("*.crdownload"))
                if crdownload_files:
                    print(f"   ⏳ Download in progress... ({elapsed}s)", end="\r")
                
                # Check for any new PDF files (WHO may use different filename)
                if not download_found:
                    pdf_files = list(self.download_dir.glob("*.pdf"))
                    for pdf_file in pdf_files:
                        # Check if this is a recently created file (within last 30 seconds)
                        file_age = time.time() - pdf_file.stat().st_mtime
                        if file_age < 30 and pdf_file.stat().st_size > 10_000:
                            # Found a new PDF - rename it to our expected filename
                            print(f"\n   📝 Renaming: {pdf_file.name} → {guideline.filename}")
                            try:
                                pdf_file.rename(output_path)
                                print(f"   ✅ Downloaded: {guideline.filename} ({output_path.stat().st_size:,} bytes)")
                                return True
                            except Exception as e:
                                print(f"   ⚠️  Could not rename file: {e}")
                                # File exists but couldn't rename - still count as success
                                if pdf_file.stat().st_size > 10_000:
                                    return True
                
                time.sleep(1)
                elapsed += 1
            
            # Final check - look for any PDF file downloaded in the last minute
            pdf_files = list(self.download_dir.glob("*.pdf"))
            for pdf_file in pdf_files:
                file_age = time.time() - pdf_file.stat().st_mtime
                if file_age < 60 and pdf_file.stat().st_size > 10_000:
                    print(f"\n   📝 Found downloaded file: {pdf_file.name}")
                    try:
                        pdf_file.rename(output_path)
                        print(f"   ✅ Downloaded: {guideline.filename} ({output_path.stat().st_size:,} bytes)")
                        return True
                    except Exception as e:
                        print(f"   ⚠️  Could not rename: {e}, but file exists")
                        return True
            
            # Check one final time if expected file exists
            if output_path.exists():
                size = output_path.stat().st_size
                if size > 10_000:
                    print(f"   ✅ Downloaded: {guideline.filename} ({size:,} bytes)")
                    return True
                else:
                    print(f"   ⚠️  Downloaded file is too small ({size} bytes)")
                    output_path.unlink()
                    return False
            
            print("   ⏱️  Download timed out or file not found")
            return False
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            return False
    
    def download_all(self, guidelines: List[WHOGuideline], force: bool = False):
        """
        Download multiple guidelines.
        
        Args:
            guidelines: List of WHOGuideline objects
            force: If True, re-download existing files
        """
        if not self.setup_driver():
            return
        
        try:
            successful = 0
            failed = 0
            skipped = 0
            
            for i, guideline in enumerate(guidelines, 1):
                print(f"\n{'='*60}")
                print(f"Progress: {i}/{len(guidelines)}")
                
                # Check if exists and skip if not forcing
                output_path = self.output_dir / guideline.filename
                if output_path.exists() and not force:
                    print(f"⏭️  Skipping {guideline.filename} (already exists)")
                    skipped += 1
                    continue
                
                result = self.download_guideline(guideline, force)
                
                if result:
                    successful += 1
                else:
                    failed += 1
                
                # Small delay between downloads to avoid rate limiting
                if i < len(guidelines):
                    time.sleep(3)
            
            # Print summary
            print(f"\n{'='*60}")
            print("📊 Download Summary:")
            print(f"   ✅ Successful: {successful}")
            print(f"   ❌ Failed: {failed}")
            print(f"   ⏭️  Skipped: {skipped}")
            print(f"   📁 Output directory: {self.output_dir}")
            
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Close the browser and cleanup resources."""
        if self.driver:
            print("\n🧹 Closing browser...")
            self.driver.quit()
            self.driver = None


def list_guidelines(guidelines: List[WHOGuideline]):
    """Print a formatted list of all available guidelines."""
    print(f"\n📚 Available WHO Guidelines ({len(guidelines)} total):\n")
    
    # Group by category
    by_category = {}
    for g in guidelines:
        if g.category not in by_category:
            by_category[g.category] = []
        by_category[g.category].append(g)
    
    for category, items in sorted(by_category.items()):
        print(f"  {category}:")
        for g in items:
            print(f"    • {g.title} ({g.year})")
            print(f"      ID: {g.id}")
            print(f"      File: {g.filename}")
        print()


def main():
    """Main entry point with CLI argument parsing."""
    parser = argparse.ArgumentParser(
        description="Download WHO clinical guideline PDFs using Selenium browser automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download all guidelines
  python download_who_pdfs_selenium.py --all
  
  # Download specific category
  python download_who_pdfs_selenium.py --category Diabetes
  
  # Download specific guideline by ID
  python download_who_pdfs_selenium.py --id who_diabetes_2020
  
  # List all available guidelines
  python download_who_pdfs_selenium.py --list
  
  # Force re-download all files
  python download_who_pdfs_selenium.py --all --force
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
        help="Download guidelines from specific category (e.g., 'Diabetes', 'Hypertension')"
    )
    
    parser.add_argument(
        "--id",
        type=str,
        help="Download specific guideline by ID (e.g., 'who_diabetes_2020')"
    )
    
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available guidelines without downloading"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/clinical_guidelines/who",
        help="Output directory for downloaded PDFs (default: data/clinical_guidelines/who)"
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-download even if file already exists"
    )
    
    args = parser.parse_args()
    
    # Handle --list
    if args.list:
        list_guidelines(WHO_GUIDELINES)
        return
    
    # Determine which guidelines to download
    guidelines_to_download = []
    
    if args.all:
        guidelines_to_download = WHO_GUIDELINES
        print(f"📥 Downloading all {len(WHO_GUIDELINES)} WHO guidelines...")
    
    elif args.category:
        guidelines_to_download = [
            g for g in WHO_GUIDELINES 
            if g.category.lower() == args.category.lower()
        ]
        if not guidelines_to_download:
            print(f"❌ No guidelines found for category: {args.category}")
            print("💡 Use --list to see all available categories")
            return
        print(f"Found {len(guidelines_to_download)} guideline(s) for category: {args.category}")
    
    elif args.id:
        guidelines_to_download = [
            g for g in WHO_GUIDELINES 
            if g.id == args.id
        ]
        if not guidelines_to_download:
            print(f"❌ Guideline not found: {args.id}")
            print("💡 Use --list to see all available IDs")
            return
    
    else:
        parser.print_help()
        return
    
    # Download
    downloader = WHOSeleniumDownloader(output_dir=args.output_dir)
    downloader.download_all(guidelines_to_download, force=args.force)


if __name__ == "__main__":
    main()
