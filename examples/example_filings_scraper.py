"""
Example: Regulatory Filings Scraper

This example demonstrates how to scrape regulatory filings from CNMV,
filter by date and entity, and download associated documents.
"""

import sys
import os
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cnmv_scraper import CNMVScraper


def get_recent_filings(days=30, entity=None):
    """
    Get filings from the last N days

    Args:
        days: Number of days to look back
        entity: Optional entity name to filter by
    """
    scraper = CNMVScraper(rate_limit=3.0)

    # Calculate date range
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    print(f"Fetching filings from {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
    if entity:
        print(f"Filtering by entity: {entity}")
    print("-" * 70)

    try:
        filings = scraper.get_filings(
            entity=entity,
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d')
        )

        if filings:
            print(f"\nFound {len(filings)} filing(s):\n")
            for i, filing in enumerate(filings, 1):
                print(f"{i}. [{filing.date}] {filing.entity}")
                print(f"   Type: {filing.filing_type}")
                print(f"   Title: {filing.title}")
                if filing.reference:
                    print(f"   Reference: {filing.reference}")
                if filing.document_url:
                    print(f"   Document: {filing.document_url}")
                print()
        else:
            print("No filings found for the specified criteria.")

        return filings

    except Exception as e:
        print(f"Error fetching filings: {e}")
        return []


def download_filing_documents(filings, output_dir="downloads"):
    """
    Download all documents from a list of filings

    Args:
        filings: List of Filing objects
        output_dir: Directory to save documents
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")

    scraper = CNMVScraper(rate_limit=5.0)  # Slower rate for downloads

    print(f"\nDownloading {len(filings)} documents...")
    print("-" * 70)

    successful = 0
    failed = 0

    for i, filing in enumerate(filings, 1):
        if not filing.document_url:
            print(f"{i}. Skipping (no document URL): {filing.title}")
            continue

        # Create filename from date and reference
        filename = f"{filing.date}_{filing.reference or i}.pdf"
        filename = filename.replace("/", "-").replace(" ", "_")
        filepath = os.path.join(output_dir, filename)

        print(f"{i}. Downloading: {filing.title[:50]}...")

        try:
            if scraper.download_document(filing.document_url, filepath):
                successful += 1
                print(f"   ✓ Saved to: {filepath}")
            else:
                failed += 1
                print(f"   ✗ Failed to download")
        except Exception as e:
            failed += 1
            print(f"   ✗ Error: {e}")

    print()
    print("-" * 70)
    print(f"Download Summary: {successful} successful, {failed} failed")


def filter_filings_by_type(filings, filing_type):
    """
    Filter filings by type

    Args:
        filings: List of Filing objects
        filing_type: Type to filter by (e.g., "Hecho Relevante")
    """
    filtered = [f for f in filings if filing_type.lower() in f.filing_type.lower()]

    print(f"\nFiltered to {len(filtered)} filings of type: {filing_type}")
    return filtered


def generate_summary_report(filings, output_file="filings_summary.txt"):
    """Generate a text summary report of filings"""

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("CNMV Regulatory Filings Summary\n")
        f.write("=" * 70 + "\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total filings: {len(filings)}\n")
        f.write("=" * 70 + "\n\n")

        # Group by entity
        by_entity = {}
        for filing in filings:
            if filing.entity not in by_entity:
                by_entity[filing.entity] = []
            by_entity[filing.entity].append(filing)

        for entity, entity_filings in sorted(by_entity.items()):
            f.write(f"\n{entity} ({len(entity_filings)} filings)\n")
            f.write("-" * 70 + "\n")

            for filing in sorted(entity_filings, key=lambda x: x.date, reverse=True):
                f.write(f"  [{filing.date}] {filing.filing_type}\n")
                f.write(f"  {filing.title}\n")
                if filing.reference:
                    f.write(f"  Ref: {filing.reference}\n")
                f.write("\n")

    print(f"Summary report saved to: {output_file}")


if __name__ == "__main__":
    print("=" * 70)
    print("CNMV Regulatory Filings Scraper")
    print("=" * 70)
    print()

    # Example 1: Get recent filings for a specific entity
    print("Example 1: Recent Filings for Banco Santander")
    print("=" * 70)
    filings = get_recent_filings(days=90, entity="Banco Santander")
    print()

    # Example 2: Get all recent filings (last 30 days)
    print("Example 2: All Recent Filings (Last 30 Days)")
    print("=" * 70)
    all_filings = get_recent_filings(days=30)
    print()

    # Example 3: Filter by filing type
    if all_filings:
        print("Example 3: Filter by Filing Type")
        print("=" * 70)
        relevant_filings = filter_filings_by_type(all_filings, "Hecho Relevante")
        print()

    # Example 4: Generate summary report
    if all_filings:
        print("Example 4: Generate Summary Report")
        print("=" * 70)
        generate_summary_report(all_filings)
        print()

    # Example 5: Download documents (commented out by default)
    # Uncomment to actually download files
    """
    if filings:
        print("Example 5: Download Filing Documents")
        print("=" * 70)
        download_filing_documents(filings[:5])  # Download first 5 only
        print()
    """

    print("=" * 70)
    print("Examples complete!")
    print("=" * 70)
