"""
Example: Bulk Download CNMV Documents

This example demonstrates various bulk download scenarios.
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bulk_download_cnmv import BulkDownloader


def example_1_download_year():
    """Example 1: Download all filings from a specific year"""
    print("=" * 70)
    print("Example 1: Download All 2025 Filings for Banco Santander")
    print("=" * 70)

    downloader = BulkDownloader(
        output_dir="example_downloads",
        rate_limit=5.0
    )

    # Download all 2025 filings
    stats = downloader.download_year_filings(
        entity="Banco Santander",
        year=2025,
        max_downloads=10  # Limit to 10 for example
    )

    print(f"\nDownload complete! Downloaded {stats['successful']} files.")


def example_2_download_recent():
    """Example 2: Download recent filings (last 90 days)"""
    print("\n" + "=" * 70)
    print("Example 2: Download Last 90 Days of BBVA Filings")
    print("=" * 70)

    downloader = BulkDownloader(
        output_dir="example_downloads",
        rate_limit=5.0
    )

    stats = downloader.download_recent_filings(
        entity="BBVA",
        days=90,
        max_downloads=5  # Limit to 5 for example
    )

    print(f"\nDownload complete! Downloaded {stats['successful']} files.")


def example_3_download_by_type():
    """Example 3: Download specific filing types only"""
    print("\n" + "=" * 70)
    print("Example 3: Download Only 'Hecho Relevante' Filings")
    print("=" * 70)

    downloader = BulkDownloader(
        output_dir="example_downloads",
        rate_limit=5.0
    )

    stats = downloader.download_filings(
        entity="Telefonica",
        start_date="2025-01-01",
        end_date="2025-12-31",
        filing_type="Hecho Relevante",
        max_downloads=5
    )

    print(f"\nDownload complete! Downloaded {stats['successful']} files.")


def example_4_multiple_entities():
    """Example 4: Download filings for multiple entities"""
    print("\n" + "=" * 70)
    print("Example 4: Download Filings for Multiple Entities")
    print("=" * 70)

    entities = ["Banco Santander", "BBVA", "Telefonica"]

    downloader = BulkDownloader(
        output_dir="example_downloads",
        rate_limit=6.0  # Slightly slower for bulk operations
    )

    for entity in entities:
        print(f"\n{'*' * 70}")
        print(f"Processing: {entity}")
        print('*' * 70)

        stats = downloader.download_recent_filings(
            entity=entity,
            days=30,
            max_downloads=3  # Just 3 per entity for example
        )

        print(f"✓ {entity}: Downloaded {stats['successful']} files")

    # Show overall statistics
    print("\n" + "=" * 70)
    print("Overall Statistics:")
    overall_stats = downloader.get_download_stats()
    print(f"Total successful downloads: {overall_stats['successful']}")
    print(f"Total failed downloads: {overall_stats['failed']}")
    print(f"Total skipped downloads: {overall_stats['skipped']}")


def example_5_list_downloads():
    """Example 5: List all downloaded files"""
    print("\n" + "=" * 70)
    print("Example 5: List All Downloaded Files")
    print("=" * 70)

    downloader = BulkDownloader(output_dir="example_downloads")

    # List all downloaded files
    files = downloader.list_downloaded_files()

    print(f"\nTotal files downloaded: {len(files)}\n")

    for i, file in enumerate(files[:10], 1):  # Show first 10
        print(f"{i}. {file['date']} - {file['entity']}")
        print(f"   {file['title'][:60]}...")
        print(f"   → {file['filename']}")
        print()

    if len(files) > 10:
        print(f"... and {len(files) - 10} more files")


def example_6_check_statistics():
    """Example 6: Check download statistics"""
    print("\n" + "=" * 70)
    print("Example 6: Check Download Statistics")
    print("=" * 70)

    downloader = BulkDownloader(output_dir="example_downloads")
    stats = downloader.get_download_stats()

    print("\nDownload Statistics:")
    print("-" * 50)
    print(f"Total downloads attempted: {stats['total']}")
    print(f"✓ Successful: {stats['successful']}")
    print(f"✗ Failed: {stats['failed']}")
    print(f"⏭ Skipped (already downloaded): {stats['skipped']}")

    if stats['total'] > 0:
        success_rate = (stats['successful'] / stats['total']) * 100
        print(f"\nSuccess rate: {success_rate:.1f}%")


def example_7_resume_download():
    """Example 7: Demonstrate resume capability"""
    print("\n" + "=" * 70)
    print("Example 7: Resume Interrupted Download")
    print("=" * 70)

    downloader = BulkDownloader(
        output_dir="example_downloads",
        rate_limit=5.0
    )

    print("\nFirst run: Download 5 files")
    stats1 = downloader.download_year_filings(
        entity="Iberdrola",
        year=2025,
        max_downloads=5
    )

    print(f"\nFirst run downloaded: {stats1['successful']} files")

    print("\n" + "-" * 70)
    print("Second run: Run the same command again")
    print("-" * 70)

    stats2 = downloader.download_year_filings(
        entity="Iberdrola",
        year=2025,
        max_downloads=5
    )

    print(f"\nSecond run downloaded: {stats2['successful']} files")
    print(f"Second run skipped: {stats2['skipped']} files")
    print("\n✓ Already-downloaded files were automatically skipped!")


if __name__ == "__main__":
    print("=" * 70)
    print("CNMV Bulk Download Examples")
    print("=" * 70)
    print("\nNote: These examples use max_downloads limits to avoid")
    print("downloading too many files. Remove or increase the limit")
    print("for production use.")
    print("=" * 70)

    # Choose which example to run
    print("\nAvailable examples:")
    print("1. Download all 2025 filings for Banco Santander")
    print("2. Download last 90 days of BBVA filings")
    print("3. Download only 'Hecho Relevante' filings")
    print("4. Download filings for multiple entities")
    print("5. List all downloaded files")
    print("6. Check download statistics")
    print("7. Demonstrate resume capability")
    print("0. Run all examples")

    choice = input("\nEnter example number (0-7): ").strip()

    if choice == "1":
        example_1_download_year()
    elif choice == "2":
        example_2_download_recent()
    elif choice == "3":
        example_3_download_by_type()
    elif choice == "4":
        example_4_multiple_entities()
    elif choice == "5":
        example_5_list_downloads()
    elif choice == "6":
        example_6_check_statistics()
    elif choice == "7":
        example_7_resume_download()
    elif choice == "0":
        # Run all examples
        example_1_download_year()
        example_2_download_recent()
        example_3_download_by_type()
        example_4_multiple_entities()
        example_5_list_downloads()
        example_6_check_statistics()
        example_7_resume_download()
    else:
        print("Invalid choice. Please run again and select 0-7.")

    print("\n" + "=" * 70)
    print("Examples complete!")
    print(f"Downloaded files are in: ./example_downloads/")
    print("=" * 70)
