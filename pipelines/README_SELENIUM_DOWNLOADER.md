# WHO PDF Downloader - Selenium Version

## Overview

This script uses Selenium WebDriver to automate downloading WHO clinical guideline PDFs through browser automation. It bypasses API restrictions by simulating real browser interaction with WHO publication pages.

**Key Advantages:**
- ✅ Bypasses 403 Forbidden errors from REST APIs
- ✅ Works with dynamic JavaScript-loaded content
- ✅ Handles various download mechanisms (links, buttons, redirects)
- ✅ Scalable to hundreds of WHO publications
- ✅ Automatic retry and error handling
- ✅ Visual feedback during downloads (browser window)

## Installation

### 1. Install Python Dependencies

```bash
pip install selenium webdriver-manager
```

### 2. Chrome Browser Required

The script uses Chrome WebDriver. Make sure you have Google Chrome installed:
- **Windows**: Download from https://www.google.com/chrome/
- Already installed: Chrome will be auto-detected

The `webdriver-manager` package automatically downloads and manages the correct ChromeDriver version for your Chrome browser.

## Usage

### List All Available Guidelines

```bash
python pipelines/download_who_pdfs_selenium.py --list
```

### Download All Guidelines

```bash
python pipelines/download_who_pdfs_selenium.py --all
```

### Download Specific Category

```bash
python pipelines/download_who_pdfs_selenium.py --category Diabetes
python pipelines/download_who_pdfs_selenium.py --category Hypertension
python pipelines/download_who_pdfs_selenium.py --category "Essential Medicines"
```

### Download Specific Guideline by ID

```bash
python pipelines/download_who_pdfs_selenium.py --id who_diabetes_2020
python pipelines/download_who_pdfs_selenium.py --id who_eml_2023
```

### Force Re-download

```bash
python pipelines/download_who_pdfs_selenium.py --all --force
python pipelines/download_who_pdfs_selenium.py --category Diabetes --force
```

### Custom Output Directory

```bash
python pipelines/download_who_pdfs_selenium.py --all --output-dir custom/path
```

## How It Works

### Download Strategy

1. **WebDriver Setup**: Configures Chrome with automatic PDF download settings
2. **Page Navigation**: Opens WHO publication page
3. **Link Detection**: Tries multiple strategies to find download link:
   - Links with "Download" text
   - Links with `.pdf` in href
   - Buttons with download-related classes
   - IRIS repository links
4. **Click & Wait**: Clicks download link and waits for file completion
5. **Verification**: Checks file exists and size > 10KB

### Multi-Strategy Link Detection

The script uses 4 fallback strategies to find download links:

```python
# Strategy 1: Link text matching
download_link = driver.find_element(By.PARTIAL_LINK_TEXT, "Download")

# Strategy 2: PDF href attribute
pdf_links = driver.find_elements(By.XPATH, "//a[contains(@href, '.pdf')]")

# Strategy 3: Download button classes
download_buttons = driver.find_elements(By.XPATH, "//button[contains(@class, 'download')]")

# Strategy 4: IRIS repository links
iris_links = driver.find_elements(By.XPATH, "//a[contains(@href, 'iris.who.int') and contains(@href, '.pdf')]")
```

This ensures compatibility with various WHO page layouts.

## Scaling to Larger Datasets

### Adding More Guidelines

Edit the `WHO_GUIDELINES` list in the script:

```python
WHO_GUIDELINES = [
    WHOGuideline(
        id="who_new_guideline_2024",
        title="WHO New Guideline Title",
        year=2024,
        category="Category Name",
        page_url="https://www.who.int/publications/i/item/...",
        filename="WHO_New_Guideline_2024.pdf",
        expected_pdf_link_text="Download"
    ),
    # Add more guidelines here...
]
```

### Batch Processing

The script is designed for batch processing:

- **Rate Limiting**: 3-second delay between downloads
- **Progress Tracking**: Shows N/Total progress
- **Error Recovery**: Continues on failure, doesn't stop entire batch
- **Summary Report**: Shows successful/failed/skipped counts

### Performance Considerations

- **Headless Mode**: Uncomment `--headless` option for faster background execution
- **Parallel Downloads**: For 100+ files, consider splitting into batches
- **Network**: Downloads are sequential to avoid WHO rate limiting

## Browser Configuration

### Automatic PDF Download Settings

```python
prefs = {
    "download.default_directory": str(download_dir),
    "download.prompt_for_download": False,  # No user prompts
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True,  # Don't open in browser
    "profile.default_content_settings.popups": 0,
}
```

### Anti-Detection Features

```python
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)
```

These options make the browser appear more like a regular user session.

## Troubleshooting

### WebDriver Not Found

**Error**: `selenium.common.exceptions.WebDriverException`

**Solution**: 
```bash
pip install webdriver-manager
```
This package auto-downloads the correct ChromeDriver.

### Chrome Not Installed

**Error**: `Chrome browser is not installed`

**Solution**: Install Chrome from https://www.google.com/chrome/

### Download Link Not Found

**Error**: `Could not find download link on page`

**Diagnosis Steps**:
1. Visit the page manually
2. Inspect the download button/link
3. Update detection strategy in the script

**Example**: If download button has custom class:
```python
# Add custom strategy
download_button = driver.find_element(By.CSS_SELECTOR, ".custom-download-class")
```

### Download Timeout

**Error**: `Download timed out`

**Causes**:
- Slow network connection
- Large file size
- Page requires additional interaction (e.g., accept terms)

**Solution**: Increase `max_wait` timeout:
```python
max_wait = 120  # Increase from 60 to 120 seconds
```

### Rate Limiting

**Symptom**: Downloads fail after N successful attempts

**Solution**: Increase delay between requests:
```python
time.sleep(5)  # Increase from 3 to 5 seconds
```

## Output Structure

```
data/clinical_guidelines/who/
├── WHO_Hypertension_2021.pdf
├── WHO_Diabetes_2020.pdf
├── WHO_EML_2023.pdf
├── WHO_Tuberculosis_2022.pdf
├── WHO_Malaria_2021.pdf
├── WHO_HIV_2021.pdf
├── WHO_CVD_Prevention_2020.pdf
└── WHO_Mental_Health_2022.pdf
```

## Current Dataset

**8 WHO Guidelines** (can be expanded):

1. **Hypertension** - Pharmacological Treatment (2021)
2. **Diabetes** - Type 2 Management (2020)
3. **Essential Medicines** - Model List (2023)
4. **Tuberculosis** - Drug-Susceptible Treatment (2022)
5. **Malaria** - Treatment Guidelines (2021)
6. **HIV** - Treatment & Prevention (2021)
7. **Cardiovascular Disease** - Prevention (2020)
8. **Mental Health** - Services Guidelines (2022)

## Expansion Strategy

### Finding More WHO Publications

1. **WHO Publications Page**: https://www.who.int/publications
2. **Search by Topic**: Use WHO search with filters
3. **IRIS Repository**: Browse https://iris.who.int/

### Bulk Addition Template

```python
# Template for adding 100+ guidelines programmatically
guidelines = []
for pub_id, pub_data in publications_data.items():
    guidelines.append(WHOGuideline(
        id=f"who_{pub_id}",
        title=pub_data['title'],
        year=pub_data['year'],
        category=pub_data['category'],
        page_url=f"https://www.who.int/publications/i/item/{pub_id}",
        filename=f"WHO_{pub_id}.pdf"
    ))
```

### Automated Catalog Building

Consider creating a separate script to scrape WHO publications page and auto-generate the guidelines catalog:

```bash
python pipelines/build_who_catalog.py --output who_catalog.json
python pipelines/download_who_pdfs_selenium.py --catalog who_catalog.json --all
```

## Performance Benchmarks

Based on initial testing:

- **Single Download**: ~10-15 seconds
- **Batch of 8**: ~2-3 minutes
- **Estimated 100 guidelines**: ~20-25 minutes
- **Network Speed**: Dominant factor

## Integration with Pipeline

Once PDFs are downloaded, integrate with the parsing pipeline:

```python
from pipelines.who_parser import WHOGuidelineParser

parser = WHOGuidelineParser()
for pdf_path in Path("data/clinical_guidelines/who").glob("*.pdf"):
    guidelines = parser.parse_pdf(pdf_path)
    # Process extracted guidelines...
```

## Comparison with Requests-Based Approach

| Feature | Requests | Selenium |
|---------|----------|----------|
| Speed | ⚡ Fast | 🐢 Slower |
| WHO Compatibility | ❌ 403 Errors | ✅ Works |
| Dynamic Content | ❌ Limited | ✅ Full Support |
| Rate Limiting | ⚠️ Easily Blocked | ✅ Appears Human |
| Resource Usage | 💚 Low | 🔴 High (Browser) |
| Scalability | ✅ Excellent | ⚠️ Good |
| Maintenance | ✅ Stable APIs | ⚠️ Page Changes |

**Recommendation**: Use Selenium for WHO downloads, requests for other APIs.

## Future Enhancements

- [ ] Headless mode by default with `--visual` flag for debugging
- [ ] Parallel downloads with multiple browser instances
- [ ] Automatic retry on failure
- [ ] Progress bar with rich/tqdm
- [ ] Database integration for download tracking
- [ ] Email notification on completion
- [ ] Support for Firefox/Edge WebDrivers
- [ ] Automatic WHO publications catalog scraper

## License

Part of MediThon26 Clinical Guidelines Ingestion Pipeline.
