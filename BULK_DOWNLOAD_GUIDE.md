# CNMV Bulk Download Guide

Complete guide for mass downloading documents from CNMV using the bulk download tools.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Download Methods](#download-methods)
3. [Common Use Cases](#common-use-cases)
4. [Configuration File Method](#configuration-file-method)
5. [Progress Tracking & Resume](#progress-tracking--resume)
6. [Best Practices](#best-practices)
7. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Method 1: Command Line (Easiest)

Download all 2025 filings for a specific entity:

```bash
python bulk_download_cnmv.py --entity "Banco Santander" --year 2025
```

Download last 90 days:

```bash
python bulk_download_cnmv.py --entity "BBVA" --days 90
```

Download with limit (test first with small number):

```bash
python bulk_download_cnmv.py --entity "Telefonica" --year 2025 --max 10
```

### Method 2: Python Script

```python
from bulk_download_cnmv import BulkDownloader

# Create downloader
downloader = BulkDownloader(output_dir="my_downloads", rate_limit=5.0)

# Download all 2025 filings
downloader.download_year_filings(
    entity="Banco Santander",
    year=2025
)

# Download recent filings
downloader.download_recent_filings(
    entity="BBVA",
    days=90,
    max_downloads=100
)
```

---

## Download Methods

### 1. By Year

Download all filings from a specific year:

**Command Line:**
```bash
python bulk_download_cnmv.py --entity "Banco Santander" --year 2025
```

**Python:**
```python
downloader.download_year_filings(entity="Banco Santander", year=2025)
```

### 2. By Recent Days

Download filings from the last N days:

**Command Line:**
```bash
python bulk_download_cnmv.py --entity "BBVA" --days 90
```

**Python:**
```python
downloader.download_recent_filings(entity="BBVA", days=90)
```

### 3. By Date Range

Download filings within a specific date range:

**Command Line:**
```bash
python bulk_download_cnmv.py --entity "Telefonica" --start 2025-01-01 --end 2025-03-31
```

**Python:**
```python
downloader.download_filings(
    entity="Telefonica",
    start_date="2025-01-01",
    end_date="2025-03-31"
)
```

### 4. By Filing Type

Download only specific types of filings (e.g., "Hecho Relevante"):

**Command Line:**
```bash
python bulk_download_cnmv.py --entity "Iberdrola" --year 2025 --type "Hecho Relevante"
```

**Python:**
```python
downloader.download_year_filings(
    entity="Iberdrola",
    year=2025,
    filing_type="Hecho Relevante"
)
```

### 5. With Download Limit

Limit the number of files downloaded (useful for testing):

**Command Line:**
```bash
python bulk_download_cnmv.py --entity "Repsol" --year 2025 --max 10
```

**Python:**
```python
downloader.download_year_filings(entity="Repsol", year=2025, max_downloads=10)
```

---

## Common Use Cases

### Use Case 1: Download All Documents for a Company

**Goal:** Get all available documents for Banco Santander from 2024-2025

```bash
# Download 2024
python bulk_download_cnmv.py --entity "Banco Santander" --year 2024

# Download 2025
python bulk_download_cnmv.py --entity "Banco Santander" --year 2025
```

**Output Structure:**
```
cnmv_downloads/
└── Banco_Santander/
    ├── 20240115_Banco_Santander_Hecho_Relevante_0001.pdf
    ├── 20240220_Banco_Santander_Folleto_0002.pdf
    └── ...
```

### Use Case 2: Monitor Recent Filings

**Goal:** Keep up-to-date with the last 30 days of filings

```bash
# Run this regularly (e.g., weekly)
python bulk_download_cnmv.py --entity "BBVA" --days 30
```

The script automatically skips already-downloaded files, so you can run it repeatedly.

### Use Case 3: Download Quarterly Reports

**Goal:** Download all Q1 2025 filings for analysis

```bash
python bulk_download_cnmv.py \
    --entity "Telefonica" \
    --start 2025-01-01 \
    --end 2025-03-31
```

### Use Case 4: Build Historical Database

**Goal:** Download 5 years of data for multiple companies

```python
from bulk_download_cnmv import BulkDownloader

entities = ["Banco Santander", "BBVA", "Telefonica", "Iberdrola", "Repsol"]
years = [2021, 2022, 2023, 2024, 2025]

downloader = BulkDownloader(output_dir="historical_data", rate_limit=6.0)

for entity in entities:
    for year in years:
        print(f"\nDownloading {entity} - {year}")
        downloader.download_year_filings(entity=entity, year=year)

        # Show progress
        stats = downloader.get_download_stats()
        print(f"Total downloaded so far: {stats['successful']}")
```

**Estimated time:** For 5 companies × 5 years × ~100 docs/year = ~2,500 documents
With 6 second rate limit: ~4 hours

### Use Case 5: Download Only Important Filings

**Goal:** Download only "Hecho Relevante" (Material Events) for analysis

```bash
python bulk_download_cnmv.py \
    --entity "Iberdrola" \
    --year 2025 \
    --type "Hecho Relevante"
```

### Use Case 6: Test Before Bulk Download

**Goal:** Test the download process with a small sample first

```bash
# Test with 5 documents first
python bulk_download_cnmv.py --entity "Repsol" --year 2025 --max 5

# If successful, download everything
python bulk_download_cnmv.py --entity "Repsol" --year 2025
```

---

## Configuration File Method

For complex multi-entity downloads, use a configuration file.

### Step 1: Copy Example Config

```bash
cp download_config.example.json download_config.json
```

### Step 2: Edit Configuration

```json
{
  "download_jobs": [
    {
      "name": "My Download Job",
      "entity": "Banco Santander",
      "year": 2025,
      "filing_type": null,
      "max_downloads": null,
      "enabled": true
    }
  ],
  "settings": {
    "output_directory": "cnmv_downloads",
    "rate_limit": 5.0
  }
}
```

### Step 3: Run Config-Based Download

```python
import json
from bulk_download_cnmv import BulkDownloader

# Load config
with open('download_config.json', 'r') as f:
    config = json.load(f)

# Create downloader with settings
downloader = BulkDownloader(
    output_dir=config['settings']['output_directory'],
    rate_limit=config['settings']['rate_limit']
)

# Process each job
for job in config['download_jobs']:
    if not job.get('enabled', True):
        continue

    print(f"\nProcessing: {job['name']}")

    if 'year' in job:
        downloader.download_year_filings(
            entity=job['entity'],
            year=job['year'],
            filing_type=job.get('filing_type'),
            max_downloads=job.get('max_downloads')
        )
    elif 'days' in job:
        downloader.download_recent_filings(
            entity=job['entity'],
            days=job['days'],
            filing_type=job.get('filing_type'),
            max_downloads=job.get('max_downloads')
        )
```

---

## Progress Tracking & Resume

### Download Manifest

Every download creates a manifest file: `cnmv_downloads/download_manifest.json`

This file tracks:
- ✅ Successfully downloaded files
- ❌ Failed downloads
- 📊 Overall statistics

### Resume Interrupted Downloads

If your download is interrupted:

```bash
# Just run the same command again
python bulk_download_cnmv.py --entity "Banco Santander" --year 2025
```

The script automatically:
1. Checks the manifest
2. Skips already-downloaded files
3. Continues from where it left off

### Check Download Statistics

**Command Line:**
```bash
python bulk_download_cnmv.py --stats
```

**Output:**
```
Download Statistics:
==================================================
Total downloads attempted: 245
Successful: 238
Failed: 3
Skipped: 4
```

### List Downloaded Files

**Command Line:**
```bash
# All downloaded files
python bulk_download_cnmv.py --list

# For specific entity
python bulk_download_cnmv.py --list --entity "Banco Santander"
```

**Python:**
```python
downloader = BulkDownloader()
files = downloader.list_downloaded_files(entity="Banco Santander")

for f in files:
    print(f"{f['date']}: {f['title']}")
    print(f"  → {f['filename']}")
```

---

## Best Practices

### 1. Start Small, Scale Up

```bash
# ✅ Good: Test with 10 files first
python bulk_download_cnmv.py --entity "Santander" --year 2025 --max 10

# ✅ Good: Then download everything
python bulk_download_cnmv.py --entity "Santander" --year 2025
```

### 2. Use Appropriate Rate Limiting

```bash
# For small downloads (< 50 files)
--rate-limit 3.0

# For medium downloads (50-200 files)
--rate-limit 5.0  # Default

# For large downloads (> 200 files)
--rate-limit 8.0

# For overnight bulk downloads
--rate-limit 10.0
```

### 3. Organize Your Downloads

```python
# Organize by entity
downloader = BulkDownloader(output_dir="cnmv_data/by_entity")

# Or by project
downloader = BulkDownloader(output_dir="project_name/cnmv_filings")
```

### 4. Monitor Disk Space

Check available space before large downloads:

```bash
# Check disk space
df -h .

# Estimate: ~100-500 KB per PDF
# 1000 PDFs ≈ 100-500 MB
```

### 5. Download During Off-Peak Hours

For very large downloads, run overnight or on weekends to:
- Reduce load on CNMV servers
- Avoid potential rate limiting
- Not tie up your connection

### 6. Keep Logs

Redirect output to a log file:

```bash
python bulk_download_cnmv.py --entity "Santander" --year 2025 > download.log 2>&1
```

### 7. Validate Downloads

Check the manifest for failed downloads:

```python
import json

with open('cnmv_downloads/download_manifest.json', 'r') as f:
    manifest = json.load(f)

failed = [d for d in manifest['downloads'] if d['status'] == 'failed']
print(f"Failed downloads: {len(failed)}")

for f in failed:
    print(f"  - {f['date']}: {f['title']}")
```

---

## Troubleshooting

### Problem: Getting 403 Forbidden Errors

**Cause:** Rate limit too aggressive or IP temporarily blocked

**Solution:**
```bash
# Increase rate limit
python bulk_download_cnmv.py --entity "Santander" --year 2025 --rate-limit 10.0

# Wait 30 minutes and try again
# Consider using the advanced scraper (browser-based) for problematic cases
```

### Problem: Download Stops/Hangs

**Cause:** Network issue or CNMV server timeout

**Solution:**
1. Press Ctrl+C to stop
2. Run the same command again (it will resume)
3. Check your internet connection

### Problem: Files Are Corrupted/Empty

**Cause:** Download interrupted or failed silently

**Solution:**
```python
# Check for files smaller than 10 KB (likely corrupted)
import os
from pathlib import Path

for pdf in Path('cnmv_downloads').rglob('*.pdf'):
    size = os.path.getsize(pdf)
    if size < 10000:  # Less than 10 KB
        print(f"Possibly corrupted: {pdf} ({size} bytes)")
        # Delete and re-download
        os.remove(pdf)
```

### Problem: Running Out of Disk Space

**Solution:**
```bash
# Compress older downloads
tar -czf santander_2024.tar.gz cnmv_downloads/Banco_Santander/2024*.pdf
rm cnmv_downloads/Banco_Santander/2024*.pdf

# Or move to external storage
mv cnmv_downloads/ /mnt/external_drive/
```

### Problem: Want to Re-download Everything

**Solution:**
```bash
# Delete manifest to start fresh
rm cnmv_downloads/download_manifest.json

# Or delete everything
rm -rf cnmv_downloads/
python bulk_download_cnmv.py --entity "Santander" --year 2025
```

### Problem: Specific Document Won't Download

**Cause:** Document may not be available or URL is broken

**Solution:**
1. Note the URL from the manifest
2. Try downloading manually in browser
3. Contact CNMV if document should be available

---

## Advanced: Parallel Downloads for Multiple Entities

**Warning:** Only use this for small downloads or with very long rate limits

```python
from bulk_download_cnmv import BulkDownloader
from concurrent.futures import ThreadPoolExecutor
import time

entities = ["Banco Santander", "BBVA", "Telefonica"]

def download_entity(entity):
    downloader = BulkDownloader(
        output_dir=f"cnmv_downloads",
        rate_limit=15.0  # Very conservative for parallel
    )
    return downloader.download_year_filings(entity=entity, year=2025)

# Parallel download (max 2 at a time)
with ThreadPoolExecutor(max_workers=2) as executor:
    results = list(executor.map(download_entity, entities))

print("All downloads complete!")
```

---

## Summary

### Quick Reference

| Task | Command |
|------|---------|
| Download by year | `--year 2025` |
| Download recent | `--days 90` |
| Download date range | `--start 2025-01-01 --end 2025-03-31` |
| Filter by type | `--type "Hecho Relevante"` |
| Limit downloads | `--max 10` |
| Set rate limit | `--rate-limit 5.0` |
| Show statistics | `--stats` |
| List files | `--list` |

### Recommended Workflow

1. **Test** with `--max 5` to verify everything works
2. **Download** a small batch first (30 days or 50 files)
3. **Verify** files are correct and not corrupted
4. **Scale up** to full download
5. **Monitor** the manifest for failures
6. **Re-run** for failed downloads or resume interrupted ones

### Need Help?

- Check the manifest file for detailed download status
- Use `--stats` to see overall progress
- Increase `--rate-limit` if getting blocked
- Start with small `--max` value to test first

Happy downloading! 📥
