# WHO PDF Downloader - Usage Guide

## Overview

Script to download WHO clinical guideline PDFs from the WHO IRIS repository.

**File:** `pipelines/download_who_pdfs.py`

## Quick Start

```bash
# List all available guidelines
python pipelines/download_who_pdfs.py --list

# Download all guidelines (may require manual intervention)
python pipelines/download_who_pdfs.py --all

# Download specific category
python pipelines/download_who_pdfs.py --category hypertension
python pipelines/download_who_pdfs.py --category diabetes

# Custom output directory
python pipelines/download_who_pdfs.py --all --output data/pdfs

# Force re-download existing files
python pipelines/download_who_pdfs.py --all --force
```

## Available Guidelines

| Category | Year | Title |
|----------|------|-------|
| Hypertension | 2021 | WHO Guidelines for Management of Hypertension |
| Diabetes | 2020 | WHO Guidelines for Management of Type 2 Diabetes |
| Essential Medicines | 2023 | WHO Model List of Essential Medicines (EML) |
| Tuberculosis | 2022 | WHO Guidelines for Treatment of Drug-Susceptible Tuberculosis |
| Malaria | 2021 | WHO Guidelines for Malaria Treatment |
| HIV | 2021 | WHO Guidelines for HIV Treatment and Prevention |
| Cardiovascular Disease | 2020 | WHO Guidelines for Cardiovascular Disease Prevention |
| Mental Health | 2022 | WHO Guidelines for Mental Health Services |

## Important Notes

### WHO IRIS Access Restrictions

⚠️ **Important:** WHO IRIS repository has strict access controls. Automated downloads frequently fail with:
- **403 Forbidden** - REST API endpoints blocked
- **HTML responses** - Handle URLs require authentication
- **Rate limiting** - Too many requests blocked

**Recommended Approach: Manual Download**

The most reliable method is to manually download PDFs from WHO website.

#### Step-by-Step Manual Download

1. **Visit WHO Publication Page**
   - Open URL from `--list` output
   - Example: https://www.who.int/publications/i/item/9789240033986

2. **Find Download Link**
   - Look for "Download" button (usually top-right)
   - Or click "Full text PDF" link
   - Or search page source for `.pdf` links

3. **Save to Correct Location**
   ```
   data/raw/who_guidelines/WHO_Hypertension_2021.pdf
   ```

4. **Verify File**
   - File size should be > 1MB
   - Open in PDF reader to confirm validity

### Alternative Access Methods

The WHO IRIS repository (apps.who.int/iris) may have:
- **Rate limiting** - Too many requests in short time
- **Authentication requirements** - Some documents require login
- **403 Forbidden errors** - Access control policies

### Alternative Download Methods

#### Method 1: Manual Download (Recommended)

1. Visit the WHO publication page (URLs in `--list` output)
2. Look for "Download" or "Full text PDF" button
3. Save to `data/raw/who_guidelines/` with the correct filename

Example for Hypertension guideline:
- Visit: https://www.who.int/publications/i/item/9789240033986
- Click "Download" button
- Save as: `WHO_Hypertension_2021.pdf`

#### Method 2: Bulk Data Request

Contact WHO IRIS team for programmatic access:
- Email: iris@who.int
- Request: Bulk download access or API credentials
- Mention: Research/academic use case

#### Method 3: Direct PDF Links (if available)

Some WHO guidelines have direct PDF links:
```
https://www.who.int/publications/i/item/[ISBN]/[guideline].pdf
```

Check the publication page HTML source for direct links.

#### Method 4: Use Selenium/Browser Automation

For guidelines with JavaScript-based downloads:
```python
from selenium import webdriver
# Navigate, login, download
```

## Output

Downloaded PDFs are saved to:
```
data/raw/who_guidelines/
├── WHO_Hypertension_2021.pdf
├── WHO_Diabetes_2020.pdf
├── WHO_EML_2023.pdf
├── WHO_Tuberculosis_2022.pdf
├── WHO_Malaria_2021.pdf
├── WHO_HIV_2021.pdf
├── WHO_CVD_Prevention_2020.pdf
└── WHO_Mental_Health_2022.pdf
```

## Parsing Downloaded PDFs

After downloading, use the PDF parser:

```bash
# Test parsing
python pipelines/test_who_guidelines.py

# Production parsing (not yet implemented)
python pipelines/who_guidelines_downloader.py --parse
```

## Error Handling

The script handles:
- ✅ Already downloaded files (skips unless `--force`)
- ✅ 403 Forbidden errors (shows manual download instructions)
- ✅ Network errors (retries with backoff)
- ✅ Invalid PDFs (validates file size)
- ✅ Progress tracking (shows download percentage)

## Rate Limiting

The script includes:
- 2-second delay between downloads
- Respectful User-Agent header
- Connection reuse (session)

## Dependencies

```bash
pip install requests
```

Optional (for web scraping):
```bash
pip install beautifulsoup4 lxml
```

Optional (for PDF parsing):
```bash
pip install pdfplumber
```

## Troubleshooting

### 403 Forbidden Error

**Problem:** WHO IRIS blocks automated downloads

**Solutions:**
1. Manual download from publication page
2. Request API access from iris@who.int
3. Use institutional access (if available)
4. Try different User-Agent strings
5. Add delays between requests

### Incomplete Downloads

**Problem:** PDF file too small (<10KB)

**Solutions:**
1. Re-run with `--force` flag
2. Check internet connection
3. Verify PDF URL is still valid

### Slow Downloads

**Problem:** Large PDFs take time

**Solutions:**
1. Download one category at a time
2. Run in background
3. Use faster internet connection

## Production Deployment

### Option 1: Manual Download + Parsing
```bash
# 1. Manually download all PDFs from WHO website
# 2. Place in data/raw/who_guidelines/
# 3. Run parser
python pipelines/who_guidelines_downloader.py --parse-all
```

### Option 2: Scheduled Downloads
```bash
# Cron job (Linux/Mac)
0 0 * * 0 python pipelines/download_who_pdfs.py --all

# Task Scheduler (Windows)
# Run weekly to check for new guidelines
```

### Option 3: API Integration (if available)
```python
# If WHO provides API access
from who_api_client import WHOClient
client = WHOClient(api_key="your_key")
guidelines = client.download_guidelines(category="all")
```

## Next Steps

After downloading PDFs:
1. ✅ Parse PDFs using pdfplumber
2. ✅ Extract recommendations using NLP
3. ✅ Map drug names to RxCUI
4. ✅ Create Guideline entities
5. ✅ Load into knowledge graph

## Support

For issues:
1. Check WHO publication page directly
2. Contact iris@who.int for access issues
3. Review script logs for error details
4. Try manual download as fallback

## License

Script follows WHO content usage policies:
- Non-commercial use
- Attribution required
- Educational/research purposes

Refer to: https://www.who.int/about/policies/terms-of-use
