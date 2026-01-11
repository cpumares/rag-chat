"""
Example: RAG Integration with CNMV Scraper

This example demonstrates how to integrate the CNMV scraper with a RAG
(Retrieval-Augmented Generation) chat application for answering questions
about Spanish securities and regulatory filings.
"""

import sys
import os
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cnmv_scraper import CNMVScraper
import json


class CNMVDataCollector:
    """
    Data collector for CNMV information to use in RAG applications
    """

    def __init__(self):
        self.scraper = CNMVScraper(rate_limit=3.0)
        self.cache = {}

    def collect_entity_data(self, entity_name):
        """
        Collect comprehensive data about an entity for RAG context

        Returns a dictionary with all relevant information
        """
        print(f"Collecting data for: {entity_name}")

        data = {
            "entity": entity_name,
            "timestamp": datetime.now().isoformat(),
            "securities": [],
            "recent_filings": [],
            "funds": []
        }

        # 1. Search for securities
        try:
            securities = self.scraper.search_isin(name=entity_name)
            data["securities"] = [
                {
                    "isin": s.isin,
                    "name": s.name,
                    "type": s.type,
                    "issuer": s.issuer
                }
                for s in securities
            ]
            print(f"  Found {len(securities)} securities")
        except Exception as e:
            print(f"  Error collecting securities: {e}")

        # 2. Get recent filings (last 90 days)
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)

            filings = self.scraper.get_filings(
                entity=entity_name,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )

            data["recent_filings"] = [
                {
                    "date": f.date,
                    "title": f.title,
                    "type": f.filing_type,
                    "reference": f.reference
                }
                for f in filings
            ]
            print(f"  Found {len(filings)} recent filings")
        except Exception as e:
            print(f"  Error collecting filings: {e}")

        # 3. Get fund information if applicable
        try:
            funds = self.scraper.get_funds_registry()
            # Filter funds related to this entity
            related_funds = [
                f for f in funds
                if entity_name.lower() in (f.name or "").lower() or
                   entity_name.lower() in (f.management_company or "").lower()
            ]

            data["funds"] = [
                {
                    "code": f.code,
                    "name": f.name,
                    "management_company": f.management_company,
                    "isin": f.isin
                }
                for f in related_funds
            ]
            print(f"  Found {len(related_funds)} related funds")
        except Exception as e:
            print(f"  Error collecting funds: {e}")

        return data

    def create_rag_context(self, entity_name):
        """
        Create formatted text context for RAG system

        This returns a text representation suitable for vector embedding
        """
        data = self.collect_entity_data(entity_name)

        context = f"# {entity_name} - CNMV Data\n\n"
        context += f"Data collected: {data['timestamp']}\n\n"

        # Securities section
        if data["securities"]:
            context += "## Securities\n\n"
            for sec in data["securities"]:
                context += f"- **{sec['name']}** (ISIN: {sec['isin']})\n"
                context += f"  - Type: {sec['type']}\n"
                context += f"  - Issuer: {sec['issuer']}\n"
            context += "\n"

        # Recent filings section
        if data["recent_filings"]:
            context += "## Recent Regulatory Filings (Last 90 Days)\n\n"
            for filing in data["recent_filings"][:10]:  # Top 10 recent
                context += f"- **{filing['date']}**: {filing['title']}\n"
                context += f"  - Type: {filing['type']}\n"
                if filing['reference']:
                    context += f"  - Reference: {filing['reference']}\n"
            context += "\n"

        # Funds section
        if data["funds"]:
            context += "## Investment Funds\n\n"
            for fund in data["funds"]:
                context += f"- **{fund['name']}** (Code: {fund['code']})\n"
                if fund['isin']:
                    context += f"  - ISIN: {fund['isin']}\n"
                if fund['management_company']:
                    context += f"  - Manager: {fund['management_company']}\n"
            context += "\n"

        return context

    def save_to_json(self, data, filename):
        """Save collected data to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"Data saved to: {filename}")


def answer_question_with_cnmv_data(question, entity_name=None):
    """
    Simulate answering a question using CNMV data

    In a real RAG system, this would:
    1. Collect relevant CNMV data
    2. Create vector embeddings
    3. Store in vector database
    4. Retrieve relevant chunks
    5. Pass to LLM for answer generation
    """
    collector = CNMVDataCollector()

    print(f"\nQuestion: {question}\n")
    print("=" * 70)

    # Extract entity from question if not provided
    if not entity_name:
        # Simple keyword extraction (in production, use NER or similar)
        keywords = ["Santander", "BBVA", "Telefonica", "Iberdrola", "Repsol"]
        for keyword in keywords:
            if keyword.lower() in question.lower():
                entity_name = keyword
                break

    if entity_name:
        print(f"Identified entity: {entity_name}\n")

        # Collect context
        context = collector.create_rag_context(entity_name)

        print("RAG Context Generated:")
        print("-" * 70)
        print(context)
        print("-" * 70)

        # In a real system, you would:
        # 1. Send context + question to LLM
        # 2. Get generated answer
        # 3. Return formatted response

        print("\n[In production, this context would be sent to an LLM]")
        print("[The LLM would generate an answer based on the CNMV data]")

    else:
        print("Could not identify entity in question.")
        print("Performing general CNMV search...")


def build_cnmv_knowledge_base(entities, output_dir="cnmv_knowledge_base"):
    """
    Build a knowledge base of CNMV data for multiple entities

    This can be used to pre-populate a RAG vector database
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")

    collector = CNMVDataCollector()

    print("\nBuilding CNMV Knowledge Base")
    print("=" * 70)

    for entity in entities:
        print(f"\nProcessing: {entity}")

        # Collect data
        data = collector.collect_entity_data(entity)

        # Save JSON data
        json_file = os.path.join(output_dir, f"{entity.replace(' ', '_')}.json")
        collector.save_to_json(data, json_file)

        # Save text context for embeddings
        context = collector.create_rag_context(entity)
        txt_file = os.path.join(output_dir, f"{entity.replace(' ', '_')}_context.txt")
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write(context)
        print(f"  Context saved to: {txt_file}")

    print("\n" + "=" * 70)
    print("Knowledge base build complete!")
    print(f"Files saved to: {output_dir}")


if __name__ == "__main__":
    print("=" * 70)
    print("CNMV Scraper - RAG Integration Examples")
    print("=" * 70)

    # Example 1: Answer a question using CNMV data
    print("\nExample 1: Question Answering with CNMV Data")
    print("=" * 70)
    answer_question_with_cnmv_data(
        "What are the recent regulatory filings for Banco Santander?",
        entity_name="Banco Santander"
    )

    print("\n\n")

    # Example 2: Build knowledge base for multiple entities
    print("Example 2: Build CNMV Knowledge Base")
    print("=" * 70)

    # Spanish blue chips (IBEX 35 selection)
    entities = [
        "Banco Santander",
        "BBVA",
        "Telefonica",
        "Iberdrola",
        "Repsol"
    ]

    # Uncomment to actually build the knowledge base
    # This will make many requests to CNMV
    """
    build_cnmv_knowledge_base(entities)
    """

    print("\nNote: Knowledge base build is commented out by default.")
    print("Uncomment the function call to build the knowledge base.")
    print("This will make multiple requests to CNMV (be patient!).")

    print("\n\n")

    # Example 3: Create context for a specific entity
    print("Example 3: Generate RAG Context for Single Entity")
    print("=" * 70)

    collector = CNMVDataCollector()
    context = collector.create_rag_context("Banco Santander")

    print("Generated Context Preview:")
    print("-" * 70)
    print(context[:500] + "...")  # Show first 500 chars
    print("-" * 70)

    # Save to file
    with open("santander_rag_context.txt", 'w', encoding='utf-8') as f:
        f.write(context)
    print("\nFull context saved to: santander_rag_context.txt")

    print("\n" + "=" * 70)
    print("RAG Integration Examples Complete!")
    print("=" * 70)
