"""
Illinois UCC Scraper
--------------------
Illinois Secretary of State offers UCC search at:
  https://www.cyberdriveillinois.com/departments/business_services/ucc_division/home.html

Illinois provides UCC bulk data files (tab-delimited) available for purchase at:
  https://www.cyberdriveillinois.com/departments/business_services/ucc_division/data_files.html

File layout:
  - uccmstr.txt  : master filing records (tab-delimited)
  - uccparty.txt : party records
  - ucccollt.txt : collateral records
"""

import csv
import logging
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

from ..keywords import matches_construction_equipment
from ..models import UCCFiling
from .base import BaseStateScraper

logger = logging.getLogger(__name__)

BULK_DATA_URL = (
    "https://www.cyberdriveillinois.com/departments/business_services/"
    "ucc_division/data_files.html"
)

MASTER_COLS = [
    "FILE_NUM", "FILE_DATE", "LAPSE_DATE", "FILE_TYPE", "STATUS",
    "AMEND_NUM", "ORIG_FILE_NUM",
]
PARTY_COLS = [
    "FILE_NUM", "PARTY_SEQ", "PARTY_TYPE", "PARTY_NAME",
    "ADDR1", "ADDR2", "CITY", "STATE", "ZIP",
]
COLLATERAL_COLS = ["FILE_NUM", "SEQ_NUM", "COLLATERAL_TEXT"]


def _parse_il_date(val: str) -> date | None:
    val = (val or "").strip()
    for fmt in ("%Y%m%d", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


class IllinoisScraper(BaseStateScraper):
    state_abbr = "IL"
    state_name = "Illinois"
    search_type = "bulk_only"

    def __init__(self, start_date: date, end_date: date, data_dir: str | None = None, **kw):
        super().__init__(start_date, end_date, **kw)
        self.data_dir = Path(data_dir) if data_dir else None

    def fetch_filings(self) -> Iterator[UCCFiling]:
        if not self.data_dir or not self.data_dir.exists():
            self.log_warning(
                "No --il-data-dir provided.  "
                f"Purchase Illinois bulk UCC data from:\n  {BULK_DATA_URL}\n"
                "Then re-run with --il-data-dir pointing to the extracted folder."
            )
            return

        self.log_info(f"Loading Illinois bulk data from {self.data_dir}")
        masters = self._load_masters()
        collaterals = self._load_collateral(masters)
        debtors, secured = self._load_parties(masters)

        for fn, master in masters.items():
            collateral_text = " ".join(collaterals.get(fn, []))
            matched = matches_construction_equipment(collateral_text)
            if not matched:
                continue

            debtor = debtors.get(fn, {})
            sp = secured.get(fn, {})
            yield UCCFiling(
                filing_number=fn,
                filing_date=_parse_il_date(master.get("FILE_DATE", "")),
                lapse_date=_parse_il_date(master.get("LAPSE_DATE", "")),
                filing_type=master.get("FILE_TYPE", "").strip(),
                debtor_name=debtor.get("PARTY_NAME", "").strip(),
                debtor_address=(debtor.get("ADDR1", "") + " " + debtor.get("ADDR2", "")).strip(),
                debtor_city=debtor.get("CITY", "").strip(),
                debtor_state=debtor.get("STATE", "").strip() or "IL",
                debtor_zip=debtor.get("ZIP", "").strip(),
                secured_party_name=sp.get("PARTY_NAME", "").strip(),
                secured_party_address=(sp.get("ADDR1", "") + " " + sp.get("ADDR2", "")).strip(),
                collateral_description=collateral_text,
                source_state="IL",
                source_url=BULK_DATA_URL,
                matched_keywords=matched,
            )

    def _load_masters(self) -> dict:
        masters = {}
        f = self._find_file("uccmstr") or self._find_file("UCC_MASTER")
        if not f:
            return masters
        with open(f, encoding="latin-1", errors="replace") as fh:
            reader = csv.DictReader(fh, fieldnames=MASTER_COLS, delimiter="\t")
            for row in reader:
                fd = _parse_il_date(row.get("FILE_DATE", ""))
                if fd and self.start_date <= fd <= self.end_date:
                    masters[row["FILE_NUM"].strip()] = row
        return masters

    def _load_collateral(self, masters: dict) -> dict:
        collaterals: dict[str, list[str]] = {}
        f = self._find_file("ucccollt") or self._find_file("UCC_COLLATERAL")
        if not f:
            return collaterals
        with open(f, encoding="latin-1", errors="replace") as fh:
            reader = csv.DictReader(fh, fieldnames=COLLATERAL_COLS, delimiter="\t")
            for row in reader:
                fn = row["FILE_NUM"].strip()
                if fn in masters:
                    collaterals.setdefault(fn, []).append(row.get("COLLATERAL_TEXT", "").strip())
        return collaterals

    def _load_parties(self, masters: dict) -> tuple[dict, dict]:
        debtors: dict = {}
        secured: dict = {}
        f = self._find_file("uccparty") or self._find_file("UCC_PARTY")
        if not f:
            return debtors, secured
        with open(f, encoding="latin-1", errors="replace") as fh:
            reader = csv.DictReader(fh, fieldnames=PARTY_COLS, delimiter="\t")
            for row in reader:
                fn = row["FILE_NUM"].strip()
                if fn not in masters:
                    continue
                pt = row.get("PARTY_TYPE", "").strip().upper()
                if pt in ("D", "1", "DEBTOR") and fn not in debtors:
                    debtors[fn] = row
                elif pt in ("S", "2", "SECURED") and fn not in secured:
                    secured[fn] = row
        return debtors, secured

    def _find_file(self, prefix: str) -> Path | None:
        for suffix in [".txt", ".TXT", ".csv", ".CSV"]:
            p = self.data_dir / f"{prefix}{suffix}"
            if p.exists():
                return p
        return None
