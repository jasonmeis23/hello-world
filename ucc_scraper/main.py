"""
UCC Construction Equipment Filing Collector
============================================
Collects UCC-1 filings related to construction equipment purchases and
refinancing from US state Secretary of State records.

Usage examples:

  # Process Florida bulk data downloaded from FL SOS
  python -m ucc_scraper --fl-data-dir ./data/florida --output filings.csv

  # Process Texas bulk XML export
  python -m ucc_scraper --tx-data-dir ./data/texas --output filings.csv

  # Process a generic bulk file from any state
  python -m ucc_scraper --bulk-file ./data/georgia.txt --bulk-state GA --output filings.csv

  # Combine multiple sources
  python -m ucc_scraper \\
    --fl-data-dir ./data/florida \\
    --tx-data-dir ./data/texas \\
    --bulk-file ./data/nc.csv --bulk-state NC \\
    --output construction_equipment_ucc.csv \\
    --start-date 2024-06-01

  # Output as JSON Lines instead of CSV
  python -m ucc_scraper --fl-data-dir ./data/florida --output filings.jsonl --format jsonl
"""

import argparse
import logging
import sys
from datetime import date, timedelta

from .airtable import setup_airtable, upload_to_airtable
from .export import deduplicate, write_csv, write_jsonl
from .scrapers import (
    CaliforniaScraper,
    FloridaScraper,
    GenericBulkScraper,
    IllinoisScraper,
    MissouriScraper,
    TexasScraper,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger("ucc_scraper.main")


def parse_args():
    p = argparse.ArgumentParser(
        description="Collect UCC construction equipment filings from state SOS bulk data.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Date range
    default_end = date.today()
    default_start = default_end - timedelta(days=365)
    p.add_argument("--start-date", default=default_start.isoformat(),
                   help="Start date YYYY-MM-DD (default: 12 months ago)")
    p.add_argument("--end-date", default=default_end.isoformat(),
                   help="End date YYYY-MM-DD (default: today)")

    # Per-state data directories
    p.add_argument("--fl-data-dir", metavar="DIR",
                   help="Florida bulk data directory (UCC_MASTER.txt etc.)")
    p.add_argument("--tx-data-dir", metavar="DIR",
                   help="Texas bulk data directory")
    p.add_argument("--il-data-dir", metavar="DIR",
                   help="Illinois bulk data directory")
    p.add_argument("--ca-data-dir", metavar="DIR",
                   help="California bulk data directory")
    p.add_argument("--mo-data-dir", metavar="DIR",
                   help="Missouri bulk data directory (contact MO SOS at (573) 751-4936)")

    # Generic bulk files
    p.add_argument("--bulk-file", metavar="FILE", action="append", default=[],
                   help="Generic bulk file path (use with --bulk-state); repeatable")
    p.add_argument("--bulk-state", metavar="ST", action="append", default=[],
                   help="State abbr for corresponding --bulk-file; repeatable")

    # Airtable
    p.add_argument("--airtable", action="store_true",
                   help="Upload results to Airtable (requires AIRTABLE_PAT + AIRTABLE_BASE_ID env vars)")
    p.add_argument("--airtable-pat", metavar="TOKEN",
                   help="Airtable Personal Access Token (overrides AIRTABLE_PAT env var)")
    p.add_argument("--airtable-base", metavar="BASE_ID",
                   help="Airtable base ID e.g. appXXXXXXXX (overrides AIRTABLE_BASE_ID env var)")
    p.add_argument("--airtable-table", metavar="NAME", default="UCC Filings",
                   help="Airtable table name (default: 'UCC Filings')")
    p.add_argument("--airtable-setup", action="store_true",
                   help="Create the Airtable table schema before uploading")

    # Output
    p.add_argument("--output", "-o", default="ucc_construction_equipment.csv",
                   help="Output file path (default: ucc_construction_equipment.csv)")
    p.add_argument("--format", choices=["csv", "jsonl"], default="csv",
                   help="Output format (default: csv)")
    p.add_argument("--no-dedup", action="store_true",
                   help="Skip deduplication step")

    return p.parse_args()


def run():
    args = parse_args()

    start_date = date.fromisoformat(args.start_date)
    end_date = date.fromisoformat(args.end_date)

    logger.info(
        "Collecting UCC construction equipment filings from %s to %s",
        start_date, end_date,
    )

    all_filings = []

    # Florida
    if args.fl_data_dir:
        scraper = FloridaScraper(start_date, end_date, data_dir=args.fl_data_dir)
        filings = list(scraper.fetch_filings())
        logger.info("Florida: %d matching filings", len(filings))
        all_filings.extend(filings)

    # Texas
    if args.tx_data_dir:
        scraper = TexasScraper(start_date, end_date, data_dir=args.tx_data_dir)
        filings = list(scraper.fetch_filings())
        logger.info("Texas: %d matching filings", len(filings))
        all_filings.extend(filings)

    # Missouri
    if args.mo_data_dir:
        scraper = MissouriScraper(start_date, end_date, data_dir=args.mo_data_dir)
        filings = list(scraper.fetch_filings())
        logger.info("Missouri: %d matching filings", len(filings))
        all_filings.extend(filings)

    # Illinois
    if args.il_data_dir:
        scraper = IllinoisScraper(start_date, end_date, data_dir=args.il_data_dir)
        filings = list(scraper.fetch_filings())
        logger.info("Illinois: %d matching filings", len(filings))
        all_filings.extend(filings)

    # California
    if args.ca_data_dir:
        scraper = CaliforniaScraper(start_date, end_date, data_dir=args.ca_data_dir)
        filings = list(scraper.fetch_filings())
        logger.info("California: %d matching filings", len(filings))
        all_filings.extend(filings)

    # Generic bulk files
    if len(args.bulk_file) != len(args.bulk_state):
        logger.error(
            "--bulk-file and --bulk-state must be paired: got %d files and %d states.",
            len(args.bulk_file), len(args.bulk_state),
        )
        sys.exit(1)

    for filepath, state_abbr in zip(args.bulk_file, args.bulk_state):
        scraper = GenericBulkScraper(
            start_date, end_date, state_abbr=state_abbr, data_path=filepath
        )
        filings = list(scraper.fetch_filings())
        logger.info("%s (generic): %d matching filings", state_abbr.upper(), len(filings))
        all_filings.extend(filings)

    if not all_filings:
        logger.warning(
            "No data sources provided or no matching filings found.  "
            "See --help and the DATA_SOURCES.md guide for instructions."
        )
        sys.exit(0)

    # Deduplicate
    if not args.no_dedup:
        before = len(all_filings)
        all_filings = deduplicate(all_filings)
        logger.info("After dedup: %d → %d records", before, len(all_filings))

    # Write output
    if args.format == "jsonl":
        count = write_jsonl(all_filings, args.output)
    else:
        count = write_csv(all_filings, args.output)

    logger.info("Done. %d construction equipment UCC filings written to %s", count, args.output)

    # Upload to Airtable
    if args.airtable or args.airtable_pat or args.airtable_base:
        pat = args.airtable_pat or None
        base_id = args.airtable_base or None
        table_name = args.airtable_table

        if args.airtable_setup:
            import os
            _pat = pat or os.environ.get("AIRTABLE_PAT", "")
            _base = base_id or os.environ.get("AIRTABLE_BASE_ID", "")
            if _pat and _base:
                setup_airtable(_pat, _base, table_name)
            else:
                logger.error("Cannot set up Airtable table: missing PAT or base ID.")

        try:
            uploaded = upload_to_airtable(
                all_filings, pat=pat, base_id=base_id, table_name=table_name
            )
            logger.info("Airtable: %d records uploaded to '%s'", uploaded, table_name)
        except Exception as e:
            logger.error("Airtable upload failed: %s", e)


if __name__ == "__main__":
    run()
