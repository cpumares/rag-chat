"""
CNMV Bulk Document Downloader

This script allows you to mass download documents from CNMV based on various criteria:
- All filings from a specific entity
- All filings within a date range
- Specific types of filings (e.g., "Hecho Relevante", "Folleto")
- Prospectuses for specific entities

Features:
- Progress tracking with status display
- Resume capability (skips already downloaded files)
- Automatic retry on failures
- Organized file structure
- Download manifest (JSON log of all downloads)
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
import hashlib

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from cnmv_scraper import CNMVScraper, Filing


class BulkDownloader:
    """
    Bulk document downloader for CNMV
    """

    def __init__(self, output_dir: str = "cnmv_downloads", rate_limit: float = 5.0):
        """
        Initialize bulk downloader

        Args:
            output_dir: Directory to save downloads
            rate_limit: Seconds between downloads (recommend 5.0+ for bulk)
        """
        self.output_dir = Path(output_dir)
        self.scraper = CNMVScraper(rate_limit=rate_limit)
        self.manifest_file = self.output_dir / "download_manifest.json"
        self.manifest = self._load_manifest()

        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _load_manifest(self) -> Dict:
        """Load existing download manifest or create new one"""
        if self.manifest_file.exists():
            with open(self.manifest_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {
            "created": datetime.now().isoformat(),
            "downloads": [],
            "stats": {
                "total": 0,
                "successful": 0,
                "failed": 0,
                "skipped": 0
            }
        }

    def _save_manifest(self):
        """Save download manifest"""
        self.manifest["last_updated"] = datetime.now().isoformat()
        with open(self.manifest_file, 'w', encoding='utf-8') as f:
            json.dump(self.manifest, f, indent=2, ensure_ascii=False)

    def _is_already_downloaded(self, url: str) -> bool:
        """Check if a document was already downloaded"""
        for download in self.manifest["downloads"]:
            if download.get("url") == url and download.get("status") == "success":
                return True
        return False

    def _generate_filename(self, filing: Filing, index: int) -> str:
        """
        Generate a clean filename for a filing document

        Format: YYYYMMDD_entity_type_index.pdf
        """
        # Clean entity name
        entity = filing.entity.replace(" ", "_").replace("/", "-")
        entity = "".join(c for c in entity if c.isalnum() or c in "_-")

        # Clean filing type
        ftype = filing.filing_type.replace(" ", "_").replace("/", "-")
        ftype = "".join(c for c in ftype if c.isalnum() or c in "_-")

        # Format: YYYYMMDD_Entity_Type_Ref.pdf
        filename = f"{filing.date.replace('-', '')}_{entity}_{ftype}"

        # Add reference if available
        if filing.reference:
            ref = filing.reference.replace("/", "-").replace(" ", "_")
            filename += f"_{ref}"
        else:
            filename += f"_{index:04d}"

        # Limit length and add extension
        filename = filename[:200] + ".pdf"

        return filename

    def download_filings(
        self,
        entity: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        filing_type: Optional[str] = None,
        max_downloads: Optional[int] = None
    ) -> Dict:
        """
        Bulk download filings based on criteria

        Args:
            entity: Entity name to filter by
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            filing_type: Type of filing to filter by
            max_downloads: Maximum number of files to download (None = all)

        Returns:
            Dictionary with download statistics
        """
        print("=" * 70)
        print("CNMV Bulk Document Downloader")
        print("=" * 70)
        print(f"Output directory: {self.output_dir}")
        print(f"Entity: {entity or 'All'}")
        print(f"Date range: {start_date or 'Any'} to {end_date or 'Any'}")
        print(f"Filing type: {filing_type or 'All'}")
        print(f"Max downloads: {max_downloads or 'Unlimited'}")
        print("=" * 70)

        # Step 1: Fetch filings list
        print("\n[1/3] Fetching filings list from CNMV...")
        filings = self.scraper.get_filings(
            entity=entity,
            start_date=start_date,
            end_date=end_date,
            filing_type=filing_type
        )

        if not filings:
            print("No filings found matching criteria.")
            return self.manifest["stats"]

        print(f"Found {len(filings)} filing(s)")

        # Filter filings with document URLs
        filings_with_docs = [f for f in filings if f.document_url]
        print(f"{len(filings_with_docs)} filing(s) have downloadable documents")

        if not filings_with_docs:
            print("No documents available for download.")
            return self.manifest["stats"]

        # Apply max_downloads limit
        if max_downloads:
            filings_with_docs = filings_with_docs[:max_downloads]
            print(f"Limited to {len(filings_with_docs)} downloads")

        # Step 2: Create entity subdirectory if filtering by entity
        if entity:
            entity_dir = self.output_dir / entity.replace(" ", "_")
            entity_dir.mkdir(exist_ok=True)
        else:
            entity_dir = self.output_dir

        # Step 3: Download documents
        print(f"\n[2/3] Downloading {len(filings_with_docs)} document(s)...")
        print("-" * 70)

        stats = {
            "total": len(filings_with_docs),
            "successful": 0,
            "failed": 0,
            "skipped": 0
        }

        for i, filing in enumerate(filings_with_docs, 1):
            print(f"\n[{i}/{len(filings_with_docs)}] {filing.title[:60]}...")

            # Check if already downloaded
            if self._is_already_downloaded(filing.document_url):
                print("  ⏭  Already downloaded (skipping)")
                stats["skipped"] += 1
                continue

            # Generate filename
            filename = self._generate_filename(filing, i)
            filepath = entity_dir / filename

            # Download with retry logic
            success = False
            max_retries = 3

            for attempt in range(max_retries):
                try:
                    if self.scraper.download_document(str(filing.document_url), str(filepath)):
                        file_size = os.path.getsize(filepath)
                        print(f"  ✓ Downloaded: {filename} ({file_size / 1024:.1f} KB)")
                        success = True

                        # Add to manifest
                        self.manifest["downloads"].append({
                            "url": filing.document_url,
                            "filename": filename,
                            "filepath": str(filepath),
                            "entity": filing.entity,
                            "date": filing.date,
                            "type": filing.filing_type,
                            "title": filing.title,
                            "size_bytes": file_size,
                            "downloaded_at": datetime.now().isoformat(),
                            "status": "success"
                        })

                        stats["successful"] += 1
                        break
                    else:
                        raise Exception("Download returned False")

                except Exception as e:
                    if attempt < max_retries - 1:
                        print(f"  ⚠ Attempt {attempt + 1} failed: {e}")
                        print(f"  ⏳ Retrying in {2 ** attempt} seconds...")
                        time.sleep(2 ** attempt)
                    else:
                        print(f"  ✗ Failed after {max_retries} attempts: {e}")

            if not success:
                stats["failed"] += 1
                # Add failed download to manifest
                self.manifest["downloads"].append({
                    "url": filing.document_url,
                    "entity": filing.entity,
                    "date": filing.date,
                    "type": filing.filing_type,
                    "title": filing.title,
                    "downloaded_at": datetime.now().isoformat(),
                    "status": "failed"
                })

            # Save manifest after each download
            self._save_manifest()

            # Show progress
            downloaded = stats["successful"] + stats["skipped"]
            remaining = stats["total"] - (downloaded + stats["failed"])
            print(f"  Progress: {downloaded}/{stats['total']} downloaded, {stats['failed']} failed, {remaining} remaining")

        # Step 3: Summary
        print("\n" + "=" * 70)
        print("[3/3] Download Complete!")
        print("=" * 70)
        print(f"Total files: {stats['total']}")
        print(f"✓ Successfully downloaded: {stats['successful']}")
        print(f"⏭ Skipped (already downloaded): {stats['skipped']}")
        print(f"✗ Failed: {stats['failed']}")
        print(f"\nFiles saved to: {entity_dir}")
        print(f"Manifest saved to: {self.manifest_file}")
        print("=" * 70)

        # Update overall stats
        self.manifest["stats"]["total"] += stats["total"]
        self.manifest["stats"]["successful"] += stats["successful"]
        self.manifest["stats"]["failed"] += stats["failed"]
        self.manifest["stats"]["skipped"] += stats["skipped"]
        self._save_manifest()

        return stats

    def download_recent_filings(
        self,
        entity: str,
        days: int = 90,
        filing_type: Optional[str] = None,
        max_downloads: Optional[int] = None
    ) -> Dict:
        """
        Download recent filings for an entity

        Args:
            entity: Entity name
            days: Number of days back to search (default 90)
            filing_type: Optional filing type filter
            max_downloads: Maximum number of files to download

        Returns:
            Download statistics
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        return self.download_filings(
            entity=entity,
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d'),
            filing_type=filing_type,
            max_downloads=max_downloads
        )

    def download_year_filings(
        self,
        entity: str,
        year: int,
        filing_type: Optional[str] = None,
        max_downloads: Optional[int] = None
    ) -> Dict:
        """
        Download all filings for an entity for a specific year

        Args:
            entity: Entity name
            year: Year (e.g., 2025)
            filing_type: Optional filing type filter
            max_downloads: Maximum number of files to download

        Returns:
            Download statistics
        """
        return self.download_filings(
            entity=entity,
            start_date=f"{year}-01-01",
            end_date=f"{year}-12-31",
            filing_type=filing_type,
            max_downloads=max_downloads
        )

    def get_download_stats(self) -> Dict:
        """Get overall download statistics"""
        return self.manifest["stats"]

    def list_downloaded_files(self, entity: Optional[str] = None) -> List[Dict]:
        """
        List all downloaded files

        Args:
            entity: Optional entity name to filter by

        Returns:
            List of download records
        """
        downloads = self.manifest["downloads"]

        if entity:
            downloads = [d for d in downloads if d.get("entity") == entity]

        return [d for d in downloads if d.get("status") == "success"]


# CLI interface
def main():
    """Command-line interface for bulk downloads"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Bulk download documents from CNMV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download all 2025 filings for Banco Santander
  python bulk_download_cnmv.py --entity "Banco Santander" --year 2025

  # Download last 90 days of filings
  python bulk_download_cnmv.py --entity "BBVA" --days 90

  # Download specific date range
  python bulk_download_cnmv.py --entity "Telefonica" --start 2025-01-01 --end 2025-03-31

  # Download only "Hecho Relevante" filings
  python bulk_download_cnmv.py --entity "Iberdrola" --year 2025 --type "Hecho Relevante"

  # Limit to first 10 documents
  python bulk_download_cnmv.py --entity "Repsol" --year 2025 --max 10
        """
    )

    parser.add_argument("--entity", help="Entity name to download from")
    parser.add_argument("--year", type=int, help="Year to download (e.g., 2025)")
    parser.add_argument("--days", type=int, help="Download last N days of filings")
    parser.add_argument("--start", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", help="End date (YYYY-MM-DD)")
    parser.add_argument("--type", help="Filing type to filter by")
    parser.add_argument("--max", type=int, help="Maximum number of files to download")
    parser.add_argument("--output", default="cnmv_downloads", help="Output directory")
    parser.add_argument("--rate-limit", type=float, default=5.0, help="Seconds between downloads")
    parser.add_argument("--list", action="store_true", help="List downloaded files")
    parser.add_argument("--stats", action="store_true", help="Show download statistics")

    args = parser.parse_args()

    downloader = BulkDownloader(output_dir=args.output, rate_limit=args.rate_limit)

    # Show stats
    if args.stats:
        stats = downloader.get_download_stats()
        print("\nDownload Statistics:")
        print("=" * 50)
        print(f"Total downloads attempted: {stats['total']}")
        print(f"Successful: {stats['successful']}")
        print(f"Failed: {stats['failed']}")
        print(f"Skipped: {stats['skipped']}")
        return

    # List downloaded files
    if args.list:
        files = downloader.list_downloaded_files(entity=args.entity)
        print(f"\nDownloaded files: {len(files)}")
        print("=" * 70)
        for f in files:
            print(f"{f['date']} - {f['entity']}: {f['title'][:50]}")
            print(f"  → {f['filename']}")
        return

    # Download files
    if args.year:
        # Download by year
        if not args.entity:
            print("Error: --entity is required when using --year")
            return
        downloader.download_year_filings(
            entity=args.entity,
            year=args.year,
            filing_type=args.type,
            max_downloads=args.max
        )
    elif args.days:
        # Download recent days
        if not args.entity:
            print("Error: --entity is required when using --days")
            return
        downloader.download_recent_filings(
            entity=args.entity,
            days=args.days,
            filing_type=args.type,
            max_downloads=args.max
        )
    elif args.start or args.end:
        # Download by date range
        downloader.download_filings(
            entity=args.entity,
            start_date=args.start,
            end_date=args.end,
            filing_type=args.type,
            max_downloads=args.max
        )
    else:
        print("Error: Specify --year, --days, or --start/--end")
        parser.print_help()


if __name__ == "__main__":
    main()
