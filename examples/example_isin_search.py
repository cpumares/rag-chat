"""
Example: ISIN Code Search

This example demonstrates how to search for securities by ISIN code or name
using the CNMV scraper.
"""

import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cnmv_scraper import CNMVScraper
import json


def search_by_isin(isin_code):
    """Search for a security by ISIN code"""
    scraper = CNMVScraper(rate_limit=2.5)

    print(f"Searching for ISIN: {isin_code}")
    print("-" * 50)

    try:
        results = scraper.search_isin(isin=isin_code)

        if results:
            print(f"Found {len(results)} result(s):\n")
            for result in results:
                print(f"ISIN: {result.isin}")
                print(f"Name: {result.name}")
                print(f"Issuer: {result.issuer}")
                print(f"Type: {result.type}")
                if result.market:
                    print(f"Market: {result.market}")
                print()
        else:
            print("No results found.")

        return results

    except Exception as e:
        print(f"Error during search: {e}")
        return []


def search_by_name(name):
    """Search for securities by name"""
    scraper = CNMVScraper(rate_limit=2.5)

    print(f"Searching for securities with name: {name}")
    print("-" * 50)

    try:
        results = scraper.search_isin(name=name)

        if results:
            print(f"Found {len(results)} result(s):\n")
            for i, result in enumerate(results[:10], 1):  # Show first 10
                print(f"{i}. {result.name}")
                print(f"   ISIN: {result.isin}")
                print(f"   Issuer: {result.issuer}")
                print()

            if len(results) > 10:
                print(f"... and {len(results) - 10} more results")
        else:
            print("No results found.")

        return results

    except Exception as e:
        print(f"Error during search: {e}")
        return []


def save_results_to_json(results, filename):
    """Save search results to JSON file"""
    scraper = CNMVScraper()
    scraper.export_to_json(results, filename)
    print(f"\nResults saved to: {filename}")


if __name__ == "__main__":
    print("=" * 50)
    print("CNMV ISIN Search Examples")
    print("=" * 50)
    print()

    # Example 1: Search by specific ISIN
    print("Example 1: Search by ISIN Code")
    print("=" * 50)
    results = search_by_isin("ES0113211835")  # Banco Santander ISIN
    print()

    # Example 2: Search by company name
    print("Example 2: Search by Company Name")
    print("=" * 50)
    results = search_by_name("Santander")

    # Example 3: Save results to JSON
    if results:
        save_results_to_json(results, "santander_securities.json")

    print()
    print("=" * 50)
    print("Examples complete!")
    print("=" * 50)
