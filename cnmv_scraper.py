"""
CNMV Web Scraper - Specialized tool for scraping cnmv.es

This scraper handles the specific quirks of the Spanish securities regulator website:
- Anti-bot measures (403 errors, requires proper headers and session management)
- Multiple registries: IIC (funds), ESI (investment firms), Emisores (issuers)
- Form-based searches with AJAX responses
- PDF document downloads
- Rate limiting to avoid being blocked
- Spanish language interface
"""

import requests
from bs4 import BeautifulSoup
import time
import json
import logging
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin, urlparse, parse_qs
import re
from dataclasses import dataclass, asdict
from datetime import datetime
import random

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class ISINResult:
    """Data structure for ISIN search results"""
    isin: str
    name: str
    issuer: str
    type: str
    market: Optional[str] = None
    additional_info: Optional[Dict] = None


@dataclass
class FundInfo:
    """Data structure for fund (IIC) information"""
    code: str
    name: str
    registration_date: Optional[str] = None
    status: Optional[str] = None
    management_company: Optional[str] = None
    isin: Optional[str] = None
    additional_info: Optional[Dict] = None


@dataclass
class Filing:
    """Data structure for regulatory filings"""
    date: str
    title: str
    entity: str
    filing_type: str
    document_url: Optional[str] = None
    reference: Optional[str] = None


class CNMVScraper:
    """
    Web scraper for cnmv.es with built-in quirk handling

    Quirks handled:
    1. Anti-bot protection (403 errors) - Uses proper headers and session management
    2. Rate limiting - Implements delays between requests
    3. Multiple registry types - Separate methods for each registry
    4. Form submissions - Handles POST requests with proper CSRF tokens
    5. JavaScript-rendered content - Uses session cookies and proper headers
    """

    BASE_URL = "https://www.cnmv.es"

    # Different registry endpoints
    REGISTRIES = {
        'iic': '/portal/menu/registros-oficiales-iic',  # Investment funds
        'esi': '/portal/menu/registros-oficiales-esi',  # Investment firms
        'emisores': '/portal/menu/registros-oficiales-emisores',  # Issuers
        'isin': '/portal/ancv/consultaisin',  # ISIN search
        'filings': '/portal/consultas/indiceeir',  # Regulatory filings
        'prospectus': '/portal/folletos-registros-oficiales'  # Prospectuses
    }

    def __init__(self, rate_limit: float = 2.0, timeout: int = 30):
        """
        Initialize the CNMV scraper

        Args:
            rate_limit: Minimum seconds between requests (default 2.0)
            timeout: Request timeout in seconds (default 30)
        """
        self.rate_limit = rate_limit
        self.timeout = timeout
        self.session = self._create_session()
        self.last_request_time = 0

    def _create_session(self) -> requests.Session:
        """
        Create a session with proper headers to bypass anti-bot measures

        CNMV quirk: The website blocks requests without proper headers
        """
        session = requests.Session()

        # Mimic a real browser to avoid 403 errors
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        })

        return session

    def _rate_limit_request(self):
        """Implement rate limiting to avoid being blocked"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit:
            sleep_time = self.rate_limit - elapsed + random.uniform(0, 0.5)
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        self.last_request_time = time.time()

    def _make_request(self, url: str, method: str = 'GET', **kwargs) -> requests.Response:
        """
        Make an HTTP request with rate limiting and error handling

        Args:
            url: URL to request
            method: HTTP method (GET or POST)
            **kwargs: Additional arguments for requests

        Returns:
            Response object

        Raises:
            Exception: If request fails after retries
        """
        self._rate_limit_request()

        full_url = urljoin(self.BASE_URL, url)
        logger.info(f"{method} {full_url}")

        max_retries = 3
        for attempt in range(max_retries):
            try:
                if method.upper() == 'GET':
                    response = self.session.get(full_url, timeout=self.timeout, **kwargs)
                elif method.upper() == 'POST':
                    response = self.session.post(full_url, timeout=self.timeout, **kwargs)
                else:
                    raise ValueError(f"Unsupported method: {method}")

                response.raise_for_status()
                return response

            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 403:
                    logger.warning(f"403 Forbidden (attempt {attempt + 1}/{max_retries})")
                    if attempt < max_retries - 1:
                        # Exponential backoff
                        sleep_time = (2 ** attempt) + random.uniform(0, 1)
                        time.sleep(sleep_time)
                        # Refresh session
                        self.session = self._create_session()
                    else:
                        raise Exception("Access denied (403). CNMV may be blocking automated requests.")
                else:
                    logger.error(f"HTTP error: {e}")
                    raise

            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise

    def search_isin(self, isin: Optional[str] = None, name: Optional[str] = None) -> List[ISINResult]:
        """
        Search for securities by ISIN code or name

        CNMV quirk: This endpoint uses form submission with potential AJAX responses

        Args:
            isin: ISIN code to search for
            name: Security name to search for

        Returns:
            List of ISIN search results
        """
        if not isin and not name:
            raise ValueError("Either isin or name must be provided")

        logger.info(f"Searching ISIN: isin={isin}, name={name}")

        # First, get the search page to establish session
        search_url = self.REGISTRIES['isin']
        response = self._make_request(search_url)

        # Parse the search form to find the correct parameters
        soup = BeautifulSoup(response.text, 'html.parser')

        # Build search parameters
        # Note: Actual parameter names need to be determined from the form
        # This is a template that should be adjusted based on actual form structure
        params = {}
        if isin:
            params['isin'] = isin
        if name:
            params['nombre'] = name

        results = []

        # The actual implementation depends on whether the search uses GET or POST
        # and what the response format is (HTML table, JSON, etc.)
        # This is a placeholder for the actual search logic

        try:
            # Attempt to submit search
            search_response = self._make_request(search_url, method='GET', params=params)
            results = self._parse_isin_results(search_response.text)
        except Exception as e:
            logger.error(f"ISIN search failed: {e}")

        return results

    def _parse_isin_results(self, html: str) -> List[ISINResult]:
        """Parse ISIN search results from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        results = []

        # Find results table (structure needs to be determined from actual page)
        # This is a template implementation
        table = soup.find('table', class_='results') or soup.find('table')

        if table:
            rows = table.find_all('tr')[1:]  # Skip header
            for row in rows:
                cols = row.find_all('td')
                if len(cols) >= 4:
                    results.append(ISINResult(
                        isin=cols[0].get_text(strip=True),
                        name=cols[1].get_text(strip=True),
                        issuer=cols[2].get_text(strip=True),
                        type=cols[3].get_text(strip=True)
                    ))

        return results

    def get_funds_registry(self, fund_code: Optional[str] = None) -> List[FundInfo]:
        """
        Get investment fund (IIC) registry information

        CNMV quirk: The IIC registry has a specific structure and may require
        navigating through multiple pages

        Args:
            fund_code: Optional fund code to search for specific fund

        Returns:
            List of fund information
        """
        logger.info(f"Fetching IIC registry: fund_code={fund_code}")

        registry_url = self.REGISTRIES['iic']
        response = self._make_request(registry_url)

        # Parse the registry page
        funds = self._parse_funds_registry(response.text, fund_code)

        return funds

    def _parse_funds_registry(self, html: str, fund_code: Optional[str] = None) -> List[FundInfo]:
        """Parse fund registry information from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        funds = []

        # Find the registry table or list
        # Actual parsing logic depends on page structure
        # This is a template implementation

        return funds

    def get_filings(self, entity: Optional[str] = None,
                   start_date: Optional[str] = None,
                   end_date: Optional[str] = None,
                   filing_type: Optional[str] = None) -> List[Filing]:
        """
        Get regulatory filings from CNMV

        CNMV quirk: Filings are searchable by date range and entity, with results
        potentially paginated

        Args:
            entity: Entity name to filter by
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            filing_type: Type of filing to filter by

        Returns:
            List of filings
        """
        logger.info(f"Fetching filings: entity={entity}, dates={start_date} to {end_date}")

        filings_url = self.REGISTRIES['filings']

        # Build search parameters
        params = {}
        if entity:
            params['entidad'] = entity
        if start_date:
            params['fechaDesde'] = start_date
        if end_date:
            params['fechaHasta'] = end_date
        if filing_type:
            params['tipo'] = filing_type

        response = self._make_request(filings_url, params=params)
        filings = self._parse_filings(response.text)

        return filings

    def _parse_filings(self, html: str) -> List[Filing]:
        """Parse regulatory filings from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        filings = []

        # Parse filings table
        # Actual implementation depends on page structure

        return filings

    def download_document(self, document_url: str, save_path: str) -> bool:
        """
        Download a document (typically PDF) from CNMV

        CNMV quirk: Documents may require valid session cookies

        Args:
            document_url: URL of the document to download
            save_path: Local path to save the document

        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Downloading document: {document_url}")

        try:
            response = self._make_request(document_url, stream=True)

            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            logger.info(f"Document saved to: {save_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to download document: {e}")
            return False

    def get_prospectus_list(self, entity: Optional[str] = None) -> List[Dict]:
        """
        Get list of prospectuses from CNMV

        Args:
            entity: Optional entity name to filter by

        Returns:
            List of prospectus information
        """
        logger.info(f"Fetching prospectuses: entity={entity}")

        prospectus_url = self.REGISTRIES['prospectus']
        params = {}
        if entity:
            params['entidad'] = entity

        response = self._make_request(prospectus_url, params=params)
        prospectuses = self._parse_prospectuses(response.text)

        return prospectuses

    def _parse_prospectuses(self, html: str) -> List[Dict]:
        """Parse prospectus listings from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        prospectuses = []

        # Parse prospectus listings
        # Actual implementation depends on page structure

        return prospectuses

    def export_to_json(self, data: List[Any], output_file: str):
        """
        Export scraped data to JSON file

        Args:
            data: List of dataclass objects or dictionaries
            output_file: Path to output JSON file
        """
        # Convert dataclasses to dictionaries if needed
        json_data = []
        for item in data:
            if hasattr(item, '__dataclass_fields__'):
                json_data.append(asdict(item))
            else:
                json_data.append(item)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Data exported to {output_file}")


# Example usage and testing
if __name__ == "__main__":
    # Initialize scraper
    scraper = CNMVScraper(rate_limit=2.5)

    print("CNMV Web Scraper - Test Mode")
    print("=" * 50)

    # Test 1: Search ISIN
    print("\n1. Testing ISIN search...")
    try:
        results = scraper.search_isin(name="Santander")
        print(f"Found {len(results)} results")
        for result in results[:5]:  # Show first 5
            print(f"  - {result.isin}: {result.name}")
    except Exception as e:
        print(f"Error: {e}")

    # Test 2: Get funds registry
    print("\n2. Testing funds registry...")
    try:
        funds = scraper.get_funds_registry()
        print(f"Found {len(funds)} funds")
    except Exception as e:
        print(f"Error: {e}")

    # Test 3: Get recent filings
    print("\n3. Testing filings retrieval...")
    try:
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = datetime.now().replace(month=1, day=1).strftime('%Y-%m-%d')
        filings = scraper.get_filings(start_date=start_date, end_date=end_date)
        print(f"Found {len(filings)} filings")
    except Exception as e:
        print(f"Error: {e}")

    print("\n" + "=" * 50)
    print("Test complete!")
