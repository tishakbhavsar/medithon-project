# WHO Guidelines - Manual Download Quick Guide

## Current Status

✅ **Script Created:** `pipelines/download_who_pdfs.py`  
⚠️ **Automated Download:** Not working due to WHO IRIS access restrictions  
✅ **Solution:** Manual download (5-10 minutes)

## Quick Manual Download Steps

### 1. Create Directory
```bash
mkdir -p data/raw/who_guidelines
cd data/raw/who_guidelines
```

### 2. Download Each PDF

#### Hypertension (2021)
- **Page:** https://www.who.int/publications/i/item/9789240033986
- **Steps:** Visit → Click "Download" → Save as `WHO_Hypertension_2021.pdf`

#### Diabetes (2020)
- **Page:** https://www.who.int/publications/i/item/9789241599979
- **Steps:** Visit → Click "Download" → Save as `WHO_Diabetes_2020.pdf`

#### Essential Medicines (2023)
- **Page:** https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.02
- **Steps:** Visit → Click "Download" → Save as `WHO_EML_2023.pdf`

#### Tuberculosis (2022)
- **Page:** https://www.who.int/publications/i/item/9789240048126
- **Steps:** Visit → Click "Download" → Save as `WHO_Tuberculosis_2022.pdf`

#### Malaria (2021)
- **Page:** https://www.who.int/publications/i/item/guidelines-for-malaria
- **Steps:** Visit → Click "Download" → Save as `WHO_Malaria_2021.pdf`

#### HIV (2021)
- **Page:** https://www.who.int/publications/i/item/9789240031593
- **Steps:** Visit → Click "Download" → Save as `WHO_HIV_2021.pdf`

#### Cardiovascular Disease (2020)
- **Page:** https://www.who.int/publications/i/item/9789241549714
- **Steps:** Visit → Click "Download" → Save as `WHO_CVD_Prevention_2020.pdf`

#### Mental Health (2022)
- **Page:** https://www.who.int/publications/i/item/9789240025554
- **Steps:** Visit → Click "Download" → Save as `WHO_Mental_Health_2022.pdf`

### 3. Verify Downloads

```bash
# PowerShell
Get-ChildItem data/raw/who_guidelines/*.pdf | Select-Object Name, Length

# Expected output: 8 PDF files, each > 1MB
```

## Why Automated Download Fails

WHO IRIS repository (apps.who.int/iris) blocks automated access:

1. **REST API endpoints** (`/rest/bitstreams/`) → 403 Forbidden
2. **Handle URLs** (`/handle/10665/`) → Returns HTML instead of PDF
3. **Bitstream URLs** (`/bitstream/handle/`) → Requires authentication

This is common for institutional repositories to:
- Prevent scraping
- Track download statistics
- Enforce terms of use
- Require attribution acknowledgment

## Alternative: Bulk Access Request

For programmatic access:
- **Email:** iris@who.int
- **Request:** API credentials or bulk download access
- **Mention:** Research/academic use case
- **Typical response time:** 1-2 weeks

## After Manual Download

Once PDFs are downloaded, use the parsing pipeline:

```bash
# Parse all PDFs
python pipelines/test_who_guidelines.py

# Or integrate with master pipeline
python pipelines/master_pipeline.py --phases 4
```

## Checklist

- [ ] Created `data/raw/who_guidelines/` directory
- [ ] Downloaded Hypertension PDF (2021)
- [ ] Downloaded Diabetes PDF (2020)
- [ ] Downloaded Essential Medicines PDF (2023)
- [ ] Downloaded Tuberculosis PDF (2022)
- [ ] Downloaded Malaria PDF (2021)
- [ ] Downloaded HIV PDF (2021)
- [ ] Downloaded CVD Prevention PDF (2020)
- [ ] Downloaded Mental Health PDF (2022)
- [ ] Verified all files > 1MB
- [ ] Ready to run parsing pipeline

---

**Estimated Time:** 5-10 minutes for all 8 PDFs  
**Total Size:** ~50-100 MB
