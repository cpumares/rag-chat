# CNMV Web Scraper

A specialized Python web scraping tool designed specifically for the quirks and challenges of scraping **cnmv.es** (Comisión Nacional del Mercado de Valores - Spain's securities market regulator).

## Overview

This scraper addresses the unique challenges of the CNMV website:

- ✅ **Anti-bot protection** - Handles 403 errors with proper headers and session management
- ✅ **Rate limiting** - Built-in delays to avoid being blocked
- ✅ **Multiple registries** - Support for IIC (funds), ESI (investment firms), and Emisores (issuers)
- ✅ **Form submissions** - Handles POST requests with CSRF tokens
- ✅ **PDF downloads** - Download regulatory filings and prospectuses
- ✅ **Spanish interface** - Properly handles Spanish language content
- ✅ **Session management** - Maintains cookies and session state

## CNMV Website Quirks

### 1. Anti-Bot Measures (403 Forbidden Errors)

The CNMV website actively blocks requests that don't appear to come from a real browser. Our scraper handles this by:

- Using realistic User-Agent headers
- Maintaining session cookies
- Implementing proper Accept headers
- Adding appropriate referrer information

### 2. Rate Limiting

The website may block IP addresses that make too many requests. The scraper:

- Implements configurable delays between requests (default: 2.5 seconds)
- Adds random jitter to avoid detection patterns
- Uses exponential backoff on retries

### 3. Multiple Registry Types

CNMV has different registries with different structures:

- **IIC Registry** (`/portal/menu/registros-oficiales-iic`) - Investment funds
- **ESI Registry** (`/portal/menu/registros-oficiales-esi`) - Investment service providers
- **Emisores Registry** (`/portal/menu/registros-oficiales-emisores`) - Issuers and listed companies
- **ISIN Search** (`/portal/ancv/consultaisin`) - Securities search by ISIN code
- **Filings** (`/portal/consultas/indiceeir`) - Regulatory filings and disclosures
- **Prospectuses** (`/portal/folletos-registros-oficiales`) - Prospectus documents

### 4. No Official API

CNMV does not provide a public API. All data must be scraped from HTML pages, making this tool necessary for automated data collection.

### 5. Form-Based Searches

Many CNMV searches require form submissions with specific parameters. The scraper handles:

- GET and POST form submissions
- Hidden form fields
- CSRF tokens (if present)
- Proper parameter encoding

## Installation

```bash
# Clone the repository
cd rag-chat

# Install dependencies
pip install -r requirements.txt
```

### Optional: For JavaScript-Heavy Pages

If you need to scrape pages that heavily rely on JavaScript rendering:

```bash
# For Selenium
pip install selenium
# Download Chrome/Firefox WebDriver

# For Playwright (recommended)
pip install playwright
playwright install chromium
```

## Usage

### Basic Usage

```python
from cnmv_scraper import CNMVScraper

# Initialize scraper with rate limiting
scraper = CNMVScraper(rate_limit=2.5)

# Search for securities by ISIN or name
results = scraper.search_isin(name="Santander")
for result in results:
    print(f"{result.isin}: {result.name}")

# Get investment fund registry
funds = scraper.get_funds_registry()

# Get regulatory filings
filings = scraper.get_filings(
    entity="Banco Santander",
    start_date="2025-01-01",
    end_date="2025-12-31"
)

# Download a document
scraper.download_document(
    document_url="https://www.cnmv.es/...",
    save_path="./filing.pdf"
)

# Export data to JSON
scraper.export_to_json(results, "isin_results.json")
```

### Advanced Configuration

```python
# Custom rate limiting and timeout
scraper = CNMVScraper(
    rate_limit=3.0,  # 3 seconds between requests
    timeout=60       # 60 second request timeout
)

# Search with multiple criteria
results = scraper.search_isin(
    isin="ES0113211835",
    name="Santander"
)
```

### Working with Different Registries

```python
# Investment Funds (IIC)
funds = scraper.get_funds_registry(fund_code="1234")

# Regulatory Filings
filings = scraper.get_filings(
    entity="BBVA",
    filing_type="Hecho Relevante"
)

# Prospectuses
prospectuses = scraper.get_prospectus_list(entity="Telefonica")
```

## Data Structures

### ISINResult

```python
@dataclass
class ISINResult:
    isin: str
    name: str
    issuer: str
    type: str
    market: Optional[str] = None
    additional_info: Optional[Dict] = None
```

### FundInfo

```python
@dataclass
class FundInfo:
    code: str
    name: str
    registration_date: Optional[str] = None
    status: Optional[str] = None
    management_company: Optional[str] = None
    isin: Optional[str] = None
    additional_info: Optional[Dict] = None
```

### Filing

```python
@dataclass
class Filing:
    date: str
    title: str
    entity: str
    filing_type: str
    document_url: Optional[str] = None
    reference: Optional[str] = None
```

## Best Practices

### 1. Respect Rate Limits

Always use appropriate rate limiting to avoid being blocked:

```python
# Conservative rate limit for heavy scraping
scraper = CNMVScraper(rate_limit=5.0)
```

### 2. Handle Errors Gracefully

The scraper includes retry logic, but you should still handle potential exceptions:

```python
try:
    results = scraper.search_isin(name="Santander")
except Exception as e:
    print(f"Scraping failed: {e}")
    # Implement your error handling
```

### 3. Cache Results

To minimize requests, cache results locally:

```python
import json
import os

cache_file = "isin_cache.json"

if os.path.exists(cache_file):
    with open(cache_file, 'r') as f:
        results = json.load(f)
else:
    results = scraper.search_isin(name="Santander")
    scraper.export_to_json(results, cache_file)
```

### 4. Use Appropriate Delays

For bulk scraping, use longer delays:

```python
# For scraping hundreds of records
scraper = CNMVScraper(rate_limit=5.0)

for entity in entities:
    data = scraper.get_filings(entity=entity)
    # Process data
    time.sleep(random.uniform(5, 10))  # Extra delay between entities
```

## Troubleshooting

### Issue: Getting 403 Forbidden Errors

**Cause**: CNMV's anti-bot measures are blocking your requests.

**Solutions**:
1. Increase the `rate_limit` parameter
2. Check that you're not using a VPN or proxy that might be blocked
3. Try again later (you may have been temporarily blocked)
4. Consider using Selenium or Playwright for browser-based scraping

### Issue: Empty Results

**Cause**: The page structure may have changed, or the search parameters are incorrect.

**Solutions**:
1. Verify the search parameters match the CNMV website
2. Check if the website structure has changed
3. Enable debug logging to see the actual HTML being parsed

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Issue: Timeout Errors

**Cause**: CNMV servers are slow or unresponsive.

**Solutions**:
1. Increase the `timeout` parameter
2. Retry the request
3. Check your internet connection

## Legal and Ethical Considerations

⚠️ **Important**: When scraping CNMV or any website:

1. **Respect robots.txt**: Check CNMV's robots.txt file for restrictions
2. **Rate limiting**: Always use appropriate delays to avoid overloading servers
3. **Terms of Service**: Review CNMV's terms of service
4. **Data usage**: Ensure your use of scraped data complies with applicable laws
5. **Attribution**: If publishing scraped data, credit CNMV as the source

## Known Limitations

1. **Page structure changes**: If CNMV updates their website, the scraper may need updates
2. **JavaScript rendering**: Some pages may require browser automation (Selenium/Playwright)
3. **CAPTCHA**: The scraper cannot bypass CAPTCHA challenges
4. **Login-required content**: Currently doesn't support authenticated sessions
5. **Real-time data**: Some data may be delayed or cached on CNMV's servers

## Integration with RAG Chat Application

This scraper is designed to integrate with the RAG chat application in this repository:

```python
# In your RAG pipeline
from cnmv_scraper import CNMVScraper

scraper = CNMVScraper()

# Scrape data for RAG context
def get_cnmv_context(query):
    # Search for relevant CNMV data
    if "ISIN" in query or "código" in query:
        results = scraper.search_isin(name=query)
        return results

    elif "fondo" in query or "IIC" in query:
        funds = scraper.get_funds_registry()
        return funds

    # Add to your RAG vector database
    # ...
```

## Contributing

When contributing improvements:

1. Test thoroughly against live CNMV website
2. Handle errors gracefully
3. Document any new quirks discovered
4. Maintain backward compatibility
5. Add appropriate logging

## Resources

- **CNMV Official Website**: https://www.cnmv.es
- **ISIN Search**: https://www.cnmv.es/portal/ancv/consultaisin
- **Official Registries**: https://www.cnmv.es/portal/menu/registros-oficiales
- **InFondos Project**: https://ivgomezarnedo.github.io/projects/infondos (Similar CNMV scraping project)

## License

This tool is for educational and research purposes. Ensure compliance with CNMV's terms of service and applicable laws when using this scraper.
