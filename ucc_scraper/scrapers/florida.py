"""
Florida UCC Scraper
-------------------
Florida Division of Corporations publishes a bulk UCC dataset as downloadable
ZIP/CSV files at:
  https://dos.myflorida.com/sunbiz/forms/uniform-commercial-code/ucc-data-files/

The bulk files contain:
  - UCC_MASTER.txt  (header record per filing)
  - UCC_PARTY.txt   (debtor + secured party records)
  - UCC_COLLATERAL.txt  (collateral descriptions, when present)

These are pipe-delimited flat files.  Download them, extract, and point
--fl-data-dir at the containing folder.

If the folder is not provided this scraper emits a warning and yields nothing.
"""

import csv
import logging
import os
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

from ..keywords import matches_construction_equipment
from ..models import UCCFiling
from .base import BaseStateScraper

logger = logging.getLogger(__name__)

# ---- Florida flat-file column layouts (as of 2024 schema) ----
# UCC_MASTER.txt columns (pipe-delimited)
MASTER_COLS = [
    "FILE_NUM", "FILE_DATE", "LAPSE_DATE", "STATUS", "FILE_TYPE",
    "AMEND_FILE_NUM", "TRANS_CODE",
]

PARTY_COLS = [
    "FILE_NUM", "PARTY_TYPE", "PARTY_NAME", "ADDR1", "ADDR2",
    "CITY", "STATE", "ZIP", "COUNTRY",
]

COLLATERAL_COLS = [
    "FILE_NUM", "SEQ_NUM", "COLLATERAL_TEXT",
]


def _parse_fl_date(val: str) -> date | None:
    val = val.strip()
    for fmt in ("%Y%m%d", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


class FloridaScraper(BaseStateScraper):
    state_abbr = "FL"
    state_name = "Florida"
    search_type = "bulk_only"

    BULK_DATA_URL = (
        "https://dos.myflorida.com/sunbiz/forms/uniform-commercial-code/ucc-data-files/"
    )

    def __init__(self, start_date: date, end_date: date, data_dir: str | None = None, **kw):
        super().__init__(start_date, end_date, **kw)
        self.data_dir = Path(data_dir) if data_dir else None

    def fetch_filings(self) -> Iterator[UCCFiling]:
        if not self.data_dir or not self.data_dir.exists():
            self.log_warning(
                "No --fl-data-dir provided or directory not found.  "
                f"Download the Florida bulk UCC files from:\n  {self.BULK_DATA_URL}\n"
                "Then re-run with --fl-data-dir pointing to the extracted folder."
            )
            return

        self.log_info(f"Loading Florida bulk data from {self.data_dir}")

        # Load master records
        masters = {}
        master_file = self._find_file("UCC_MASTER")
        if master_file:
            with open(master_file, encoding="latin-1", errors="replace") as f:
                reader = csv.DictReader(f, fieldnames=MASTER_COLS, delimiter="|")
                for row in reader:
                    fd = _parse_fl_date(row.get("FILE_DATE", ""))
                    if fd and self.start_date <= fd <= self.end_date:
                        masters[row["FILE_NUM"].strip()] = row

        self.log_info(f"Found {len(masters)} master records in date range")

        # Load party records
        debtors: dict[str, dict] = {}
        secured: dict[str, dict] = {}
        party_file = self._find_file("UCC_PARTY")
        if party_file:
            with open(party_file, encoding="latin-1", errors="replace") as f:
                reader = csv.DictReader(f, fieldnames=PARTY_COLS, delimiter="|")
                for row in reader:
                    fn = row["FILE_NUM"].strip()
                    if fn not in masters:
                        continue
                    ptype = row.get("PARTY_TYPE", "").strip().upper()
                    if ptype in ("1", "D", "DEBTOR") and fn not in debtors:
                        debtors[fn] = row
                    elif ptype in ("2", "S", "SECURED") and fn not in secured:
                        secured[fn] = row

        # Load collateral
        collaterals: dict[str, list[str]] = {}
        coll_file = self._find_file("UCC_COLLATERAL")
        if coll_file:
            with open(coll_file, encoding="latin-1", errors="replace") as f:
                reader = csv.DictReader(f, fieldnames=COLLATERAL_COLS, delimiter="|")
                for row in reader:
                    fn = row["FILE_NUM"].strip()
                    if fn not in masters:
                        continue
                    collaterals.setdefault(fn, []).append(
                        row.get("COLLATERAL_TEXT", "").strip()
                    )

        # Assemble and filter filings
        for fn, master in masters.items():
            collateral_text = " ".join(collaterals.get(fn, []))
            matched = matches_construction_equipment(collateral_text)
            if not matched:
                continue

            debtor = debtors.get(fn, {})
            sp = secured.get(fn, {})
            filing = UCCFiling(
                filing_number=fn,
                filing_date=_parse_fl_date(master.get("FILE_DATE", "")),
                lapse_date=_parse_fl_date(master.get("LAPSE_DATE", "")),
                filing_type=master.get("FILE_TYPE", "").strip() or master.get("TRANS_CODE", "").strip(),
                debtor_name=debtor.get("PARTY_NAME", "").strip(),
                debtor_address=(debtor.get("ADDR1", "") + " " + debtor.get("ADDR2", "")).strip(),
                debtor_city=debtor.get("CITY", "").strip(),
                debtor_state=debtor.get("STATE", "").strip() or "FL",
                debtor_zip=debtor.get("ZIP", "").strip(),
                secured_party_name=sp.get("PARTY_NAME", "").strip(),
                secured_party_address=(sp.get("ADDR1", "") + " " + sp.get("ADDR2", "")).strip(),
                collateral_description=collateral_text,
                source_state="FL",
                source_url=self.BULK_DATA_URL,
                matched_keywords=matched,
            )
            yield filing

    def _find_file(self, prefix: str) -> Path | None:
        for suffix in [".txt", ".TXT", ".csv", ".CSV"]:
            path = self.data_dir / f"{prefix}{suffix}"
            if path.exists():
                return path
            # also handle variations like UCC_MASTER_20240101.txt
            matches = list(self.data_dir.glob(f"{prefix}*{suffix}"))
            if matches:
                return matches[0]
        return None
