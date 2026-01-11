"""
CNMV Advanced Web Scraper - Using Playwright for JavaScript-Heavy Pages

This scraper uses Playwright (browser automation) to handle CNMV pages that:
- Heavily rely on JavaScript for rendering content
- Have strict anti-bot measures (403 errors)
- Use AJAX for dynamic content loading
- Require interaction with forms and dropdowns

Installation:
    pip install playwright
    playwright install chromium
"""

import asyncio
from playwright.async_api import async_playwright, Page, Browser
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import json
import logging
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


@dataclass
class FundInfo:
    """Data structure for fund information"""
    code: str
    name: str
    registration_date: Optional[str] = None
    status: Optional[str] = None
    management_company: Optional[str] = None
    isin: Optional[str] = None


@dataclass
class Filing:
    """Data structure for regulatory filings"""
    date: str
    title: str
    entity: str
    filing_type: str
    document_url: Optional[str] = None
    reference: Optional[str] = None


class CNMVAdvancedScraper:
    """
    Advanced CNMV scraper using Playwright browser automation

    This scraper bypasses JavaScript rendering issues and anti-bot measures
    by using a real browser instance.
    """

    BASE_URL = "https://www.cnmv.es"

    # Different registry endpoints
    ENDPOINTS = {
        'isin_search': f'{BASE_URL}/portal/ancv/consultaisin?lang=en',
        'iic_registry': f'{BASE_URL}/portal/menu/registros-oficiales-iic?lang=en',
        'esi_registry': f'{BASE_URL}/portal/menu/registros-oficiales-esi?lang=en',
        'emisores_registry': f'{BASE_URL}/portal/menu/registros-oficiales-emisores?lang=en',
        'filings': f'{BASE_URL}/portal/consultas/indiceeir?lang=en',
        'prospectus': f'{BASE_URL}/portal/folletos-registros-oficiales?lang=en',
        'iic_search': f'{BASE_URL}/portal/consultas/iic/busquedaiic?lang=en'
    }

    def __init__(self, headless: bool = True, slow_mo: int = 100):
        """
        Initialize the advanced CNMV scraper

        Args:
            headless: Run browser in headless mode (default True)
            slow_mo: Slow down operations by N milliseconds (helps with rate limiting)
        """
        self.headless = headless
        self.slow_mo = slow_mo
        self.browser: Optional[Browser] = None
        self.context = None

    async def __aenter__(self):
        """Async context manager entry"""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()

    async def start(self):
        """Start the browser instance"""
        self.playwright = await async_playwright().start()

        logger.info("Launching browser...")
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo
        )

        # Create context with realistic browser settings
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            locale='es-ES',
            timezone_id='Europe/Madrid'
        )

        logger.info("Browser started successfully")

    async def close(self):
        """Close the browser instance"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("Browser closed")

    async def _human_like_delay(self, min_ms: int = 500, max_ms: int = 2000):
        """Add human-like delay to avoid detection"""
        delay = random.uniform(min_ms, max_ms) / 1000
        await asyncio.sleep(delay)

    async def _wait_for_page_load(self, page: Page):
        """Wait for page to fully load"""
        try:
            await page.wait_for_load_state('networkidle', timeout=30000)
        except Exception as e:
            logger.warning(f"Page load timeout: {e}")
            # Continue anyway, content might be partially loaded

    async def search_isin(self, isin: Optional[str] = None, name: Optional[str] = None) -> List[ISINResult]:
        """
        Search for securities by ISIN code or name using browser automation

        Args:
            isin: ISIN code to search for
            name: Security name to search for

        Returns:
            List of ISIN search results
        """
        if not isin and not name:
            raise ValueError("Either isin or name must be provided")

        logger.info(f"Searching ISIN: isin={isin}, name={name}")

        page = await self.context.new_page()

        try:
            # Navigate to ISIN search page
            logger.info(f"Navigating to: {self.ENDPOINTS['isin_search']}")
            await page.goto(self.ENDPOINTS['isin_search'], wait_until='networkidle')

            await self._human_like_delay()

            # Find and fill the search form
            # Note: These selectors need to be updated based on actual page structure
            if isin:
                # Fill ISIN field
                await page.fill('input[name*="isin"], input[id*="isin"]', isin)
            elif name:
                # Fill name field
                await page.fill('input[name*="nombre"], input[name*="name"], input[id*="nombre"]', name)

            await self._human_like_delay()

            # Submit the form
            # Try multiple possible submit button selectors
            submit_selectors = [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Buscar")',
                'button:has-text("Search")',
                'input[value*="Buscar"]'
            ]

            submitted = False
            for selector in submit_selectors:
                try:
                    await page.click(selector, timeout=2000)
                    submitted = True
                    logger.info(f"Form submitted using selector: {selector}")
                    break
                except:
                    continue

            if not submitted:
                # Try pressing Enter as fallback
                await page.press('input', 'Enter')
                logger.info("Form submitted using Enter key")

            # Wait for results to load
            await self._wait_for_page_load(page)
            await self._human_like_delay()

            # Parse results
            results = await self._parse_isin_results_from_page(page)

            logger.info(f"Found {len(results)} results")
            return results

        except Exception as e:
            logger.error(f"Error during ISIN search: {e}")
            # Take screenshot for debugging
            try:
                await page.screenshot(path=f"error_isin_search_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
            except:
                pass
            return []

        finally:
            await page.close()

    async def _parse_isin_results_from_page(self, page: Page) -> List[ISINResult]:
        """Parse ISIN search results from the page"""
        results = []

        try:
            # Wait for results table to appear
            await page.wait_for_selector('table, .results, .resultados', timeout=5000)

            # Get all table rows
            rows = await page.query_selector_all('table tr, .result-row')

            for row in rows[1:]:  # Skip header row
                try:
                    # Get all cells in the row
                    cells = await row.query_selector_all('td')

                    if len(cells) >= 4:
                        isin = await cells[0].inner_text()
                        name = await cells[1].inner_text()
                        issuer = await cells[2].inner_text()
                        sec_type = await cells[3].inner_text()

                        market = None
                        if len(cells) > 4:
                            market = await cells[4].inner_text()

                        results.append(ISINResult(
                            isin=isin.strip(),
                            name=name.strip(),
                            issuer=issuer.strip(),
                            type=sec_type.strip(),
                            market=market.strip() if market else None
                        ))
                except Exception as e:
                    logger.debug(f"Error parsing row: {e}")
                    continue

        except Exception as e:
            logger.warning(f"No results table found: {e}")

        return results

    async def search_funds(self, fund_name: Optional[str] = None,
                          management_company: Optional[str] = None) -> List[FundInfo]:
        """
        Search for investment funds (IIC)

        Args:
            fund_name: Name of the fund
            management_company: Name of the management company

        Returns:
            List of fund information
        """
        logger.info(f"Searching funds: name={fund_name}, manager={management_company}")

        page = await self.context.new_page()

        try:
            # Navigate to IIC search page
            await page.goto(self.ENDPOINTS['iic_search'], wait_until='networkidle')
            await self._human_like_delay()

            # Fill search form
            if fund_name:
                await page.fill('input[name*="nombre"], input[id*="nombre"]', fund_name)

            if management_company:
                await page.fill('input[name*="gestora"], input[name*="management"]', management_company)

            await self._human_like_delay()

            # Submit search
            await page.click('button[type="submit"], input[type="submit"]')
            await self._wait_for_page_load(page)

            # Parse results
            funds = await self._parse_fund_results_from_page(page)

            logger.info(f"Found {len(funds)} funds")
            return funds

        except Exception as e:
            logger.error(f"Error during fund search: {e}")
            return []

        finally:
            await page.close()

    async def _parse_fund_results_from_page(self, page: Page) -> List[FundInfo]:
        """Parse fund search results from the page"""
        funds = []

        try:
            await page.wait_for_selector('table, .results', timeout=5000)

            rows = await page.query_selector_all('table tr')

            for row in rows[1:]:  # Skip header
                try:
                    cells = await row.query_selector_all('td')

                    if len(cells) >= 2:
                        code = await cells[0].inner_text()
                        name = await cells[1].inner_text()

                        fund = FundInfo(
                            code=code.strip(),
                            name=name.strip()
                        )

                        # Try to get additional fields if available
                        if len(cells) > 2:
                            fund.management_company = (await cells[2].inner_text()).strip()
                        if len(cells) > 3:
                            fund.isin = (await cells[3].inner_text()).strip()

                        funds.append(fund)

                except Exception as e:
                    logger.debug(f"Error parsing fund row: {e}")
                    continue

        except Exception as e:
            logger.warning(f"No results found: {e}")

        return funds

    async def get_filings(self, entity: Optional[str] = None,
                         start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> List[Filing]:
        """
        Get regulatory filings

        Args:
            entity: Entity name to filter by
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            List of filings
        """
        logger.info(f"Fetching filings: entity={entity}, dates={start_date} to {end_date}")

        page = await self.context.new_page()

        try:
            await page.goto(self.ENDPOINTS['filings'], wait_until='networkidle')
            await self._human_like_delay()

            # Fill search form
            if entity:
                await page.fill('input[name*="entidad"], input[name*="entity"]', entity)

            if start_date:
                await page.fill('input[name*="fechaDesde"], input[name*="dateFrom"]', start_date)

            if end_date:
                await page.fill('input[name*="fechaHasta"], input[name*="dateTo"]', end_date)

            await self._human_like_delay()

            # Submit search
            await page.click('button[type="submit"], input[type="submit"]')
            await self._wait_for_page_load(page)

            # Parse filings
            filings = await self._parse_filings_from_page(page)

            logger.info(f"Found {len(filings)} filings")
            return filings

        except Exception as e:
            logger.error(f"Error fetching filings: {e}")
            return []

        finally:
            await page.close()

    async def _parse_filings_from_page(self, page: Page) -> List[Filing]:
        """Parse filings from the page"""
        filings = []

        try:
            await page.wait_for_selector('table, .results', timeout=5000)

            rows = await page.query_selector_all('table tr')

            for row in rows[1:]:  # Skip header
                try:
                    cells = await row.query_selector_all('td')

                    if len(cells) >= 4:
                        date = await cells[0].inner_text()
                        entity = await cells[1].inner_text()
                        filing_type = await cells[2].inner_text()
                        title = await cells[3].inner_text()

                        # Try to get document link
                        doc_url = None
                        link = await row.query_selector('a[href*="pdf"], a[href*="documento"]')
                        if link:
                            doc_url = await link.get_attribute('href')
                            if doc_url and not doc_url.startswith('http'):
                                doc_url = self.BASE_URL + doc_url

                        filings.append(Filing(
                            date=date.strip(),
                            entity=entity.strip(),
                            filing_type=filing_type.strip(),
                            title=title.strip(),
                            document_url=doc_url
                        ))

                except Exception as e:
                    logger.debug(f"Error parsing filing row: {e}")
                    continue

        except Exception as e:
            logger.warning(f"No filings found: {e}")

        return filings

    async def download_pdf(self, url: str, save_path: str) -> bool:
        """
        Download a PDF document

        Args:
            url: URL of the PDF
            save_path: Local path to save the file

        Returns:
            True if successful
        """
        logger.info(f"Downloading PDF: {url}")

        page = await self.context.new_page()

        try:
            # Set up download handler
            async with page.expect_download() as download_info:
                await page.goto(url)

            download = await download_info.value
            await download.save_as(save_path)

            logger.info(f"PDF saved to: {save_path}")
            return True

        except Exception as e:
            logger.error(f"Error downloading PDF: {e}")
            return False

        finally:
            await page.close()

    def export_to_json(self, data: List[Any], output_file: str):
        """Export scraped data to JSON file"""
        json_data = []
        for item in data:
            if hasattr(item, '__dataclass_fields__'):
                json_data.append(asdict(item))
            else:
                json_data.append(item)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Data exported to {output_file}")


# Example usage
async def main():
    """Example usage of the advanced scraper"""

    print("CNMV Advanced Web Scraper - Test Mode")
    print("=" * 70)
    print("Using Playwright browser automation")
    print("=" * 70)

    async with CNMVAdvancedScraper(headless=True, slow_mo=100) as scraper:
        # Test 1: Search ISIN
        print("\n1. Testing ISIN search...")
        try:
            results = await scraper.search_isin(name="Santander")
            print(f"Found {len(results)} results")
            for result in results[:5]:
                print(f"  - {result.isin}: {result.name}")

            if results:
                scraper.export_to_json(results, "isin_results.json")

        except Exception as e:
            print(f"Error: {e}")

        # Test 2: Search funds
        print("\n2. Testing fund search...")
        try:
            funds = await scraper.search_funds(fund_name="Santander")
            print(f"Found {len(funds)} funds")
            for fund in funds[:5]:
                print(f"  - {fund.code}: {fund.name}")

        except Exception as e:
            print(f"Error: {e}")

        # Test 3: Get filings
        print("\n3. Testing filings retrieval...")
        try:
            filings = await scraper.get_filings(
                entity="Banco Santander",
                start_date="2025-01-01",
                end_date="2025-12-31"
            )
            print(f"Found {len(filings)} filings")
            for filing in filings[:5]:
                print(f"  - [{filing.date}] {filing.title}")

        except Exception as e:
            print(f"Error: {e}")

    print("\n" + "=" * 70)
    print("Test complete!")


if __name__ == "__main__":
    asyncio.run(main())
