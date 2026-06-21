"""
Missouri UCC Scraper
--------------------
Missouri Secretary of State UCC search:
  https://bsd.sos.mo.gov/UCC/

Missouri's online portal searches by debtor name only — collateral keyword
searching is not supported on the public interface.

Bulk data files are available from the Missouri SOS Business Services Division:
  Phone : (573) 751-4936
  Email : corporations@sos.mo.gov
  Address: James C. Kirkpatrick State Information Center
           600 W. Main Street, Room 322
           Jefferson City, MO 65101

Request a "UCC data extract" — files are typically provided as pipe-delimited
flat files (similar to Florida's format) for a fee of approximately $50–$150.

Ask specifically for:
  - Master filing records (file number, filing date, lapse date, filing type)
  - Party records (debtor name and address, secured party name and address)
  - Collateral records (collateral description text)

Once received, point --mo-data-dir at the extracted folder.

Missouri flat-file column layout (common MO SOS format):
  MASTER : FILE_NUM | FILE_DATE | LAPSE_DATE | FILE_TYPE | STATUS
  PARTY  : FILE_NUM | PARTY_TYPE | PARTY_NAME | ADDR1 | ADDR2 | CITY | STATE | ZIP
  COLL   : FILE_NUM | SEQ_NUM | COLLATERAL_TEXT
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

BULK_REQUEST_URL = "https://bsd.sos.mo.gov/UCC/"
BULK_CONTACT = (
    "Missouri SOS Business Services: (573) 751-4936 | corporations@sos.mo.gov\n"
    "Request a UCC data extract with master, party, and collateral records."
)

MASTER_COLS = ["FILE_NUM", "FILE_DATE", "LAPSE_DATE", "FILE_TYPE", "STATUS"]
PARTY_COLS = ["FILE_NUM", "PARTY_TYPE", "PARTY_NAME", "ADDR1", "ADDR2", "CITY", "STATE", "ZIP"]
COLL_COLS = ["FILE_NUM", "SEQ_NUM", "COLLATERAL_TEXT"]

# Alternate column name sets seen in some MO data extracts
MASTER_COLS_ALT = ["FILING_NUMBER", "FILING_DATE", "LAPSE_DATE", "FILING_TYPE", "STATUS"]


def _parse_mo_date(val: str) -> date | None:
    val = (val or "").strip()
    for fmt in ("%Y%m%d", "%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


def _detect_delimiter(path: Path) -> str:
    with open(path, encoding="latin-1", errors="replace") as f:
        sample = f.read(4096)
    if sample.count("|") > sample.count("\t") and sample.count("|") > sample.count(","):
        return "|"
    if sample.count("\t") > sample.count(","):
        return "\t"
    return ","


def _find_file(data_dir: Path, prefix: str) -> Path | None:
    for suffix in (".txt", ".TXT", ".csv", ".CSV"):
        p = data_dir / f"{prefix}{suffix}"
        if p.exists():
            return p
    matches = list(data_dir.glob(f"{prefix}*"))
    return matches[0] if matches else None


class MissouriScraper(BaseStateScraper):
    state_abbr = "MO"
    state_name = "Missouri"
    search_type = "bulk_only"

    def __init__(self, start_date: date, end_date: date, data_dir: str | None = None, **kw):
        super().__init__(start_date, end_date, **kw)
        self.data_dir = Path(data_dir) if data_dir else None

    def fetch_filings(self) -> Iterator[UCCFiling]:
        if not self.data_dir or not self.data_dir.exists():
            self.log_warning(
                "No --mo-data-dir provided.  "
                f"Request Missouri bulk UCC data:\n  {BULK_CONTACT}"
            )
            return

        self.log_info(f"Loading Missouri bulk data from {self.data_dir}")

        masters = self._load_masters()
        if not masters:
            self.log_warning(
                "No master records found in MO data dir.  "
                "Expected files named UCC_MASTER.txt (or MASTER.txt / uccmstr.txt)."
            )
            return

        self.log_info(f"Found {len(masters)} master records in date range")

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
                filing_date=_parse_mo_date(
                    master.get("FILE_DATE") or master.get("FILING_DATE") or ""
                ),
                lapse_date=_parse_mo_date(master.get("LAPSE_DATE") or ""),
                filing_type=(
                    master.get("FILE_TYPE") or master.get("FILING_TYPE") or ""
                ).strip(),
                debtor_name=debtor.get("PARTY_NAME", "").strip(),
                debtor_address=(
                    debtor.get("ADDR1", "") + " " + debtor.get("ADDR2", "")
                ).strip(),
                debtor_city=debtor.get("CITY", "").strip(),
                debtor_state=debtor.get("STATE", "").strip() or "MO",
                debtor_zip=debtor.get("ZIP", "").strip(),
                secured_party_name=sp.get("PARTY_NAME", "").strip(),
                secured_party_address=(
                    sp.get("ADDR1", "") + " " + sp.get("ADDR2", "")
                ).strip(),
                collateral_description=collateral_text,
                source_state="MO",
                source_url=BULK_REQUEST_URL,
                matched_keywords=matched,
            )

    def _load_masters(self) -> dict:
        masters: dict = {}
        master_file = (
            _find_file(self.data_dir, "UCC_MASTER")
            or _find_file(self.data_dir, "MASTER")
            or _find_file(self.data_dir, "uccmstr")
            or _find_file(self.data_dir, "ucc_master")
        )
        if not master_file:
            return masters

        delim = _detect_delimiter(master_file)
        with open(master_file, encoding="latin-1", errors="replace") as f:
            # Try to detect if there's a header row
            first_line = f.readline().lower()
            f.seek(0)
            has_header = any(
                tok in first_line
                for tok in ("file_num", "filing_number", "file_date", "filing_date")
            )

            if has_header:
                reader = csv.DictReader(f, delimiter=delim)
            else:
                reader = csv.DictReader(f, fieldnames=MASTER_COLS, delimiter=delim)

            for row in reader:
                fn = (row.get("FILE_NUM") or row.get("FILING_NUMBER") or "").strip()
                if not fn:
                    continue
                fd_val = row.get("FILE_DATE") or row.get("FILING_DATE") or ""
                fd = _parse_mo_date(fd_val)
                if fd and self.start_date <= fd <= self.end_date:
                    masters[fn] = dict(row)

        return masters

    def _load_collateral(self, masters: dict) -> dict:
        collaterals: dict[str, list[str]] = {}
        coll_file = (
            _find_file(self.data_dir, "UCC_COLLATERAL")
            or _find_file(self.data_dir, "COLLATERAL")
            or _find_file(self.data_dir, "ucccollt")
            or _find_file(self.data_dir, "ucc_coll")
        )
        if not coll_file:
            return collaterals

        delim = _detect_delimiter(coll_file)
        with open(coll_file, encoding="latin-1", errors="replace") as f:
            first_line = f.readline().lower()
            f.seek(0)
            has_header = any(
                tok in first_line for tok in ("file_num", "filing_number", "collateral")
            )
            reader = (
                csv.DictReader(f, delimiter=delim)
                if has_header
                else csv.DictReader(f, fieldnames=COLL_COLS, delimiter=delim)
            )
            for row in reader:
                fn = (row.get("FILE_NUM") or row.get("FILING_NUMBER") or "").strip()
                if fn in masters:
                    text = (
                        row.get("COLLATERAL_TEXT")
                        or row.get("COLLATERAL")
                        or row.get("COLLATERAL_DESC")
                        or ""
                    ).strip()
                    if text:
                        collaterals.setdefault(fn, []).append(text)

        return collaterals

    def _load_parties(self, masters: dict) -> tuple[dict, dict]:
        debtors: dict = {}
        secured: dict = {}
        party_file = (
            _find_file(self.data_dir, "UCC_PARTY")
            or _find_file(self.data_dir, "PARTY")
            or _find_file(self.data_dir, "uccparty")
            or _find_file(self.data_dir, "ucc_party")
        )
        if not party_file:
            return debtors, secured

        delim = _detect_delimiter(party_file)
        with open(party_file, encoding="latin-1", errors="replace") as f:
            first_line = f.readline().lower()
            f.seek(0)
            has_header = any(
                tok in first_line for tok in ("file_num", "filing_number", "party_type", "party_name")
            )
            reader = (
                csv.DictReader(f, delimiter=delim)
                if has_header
                else csv.DictReader(f, fieldnames=PARTY_COLS, delimiter=delim)
            )
            for row in reader:
                fn = (row.get("FILE_NUM") or row.get("FILING_NUMBER") or "").strip()
                if fn not in masters:
                    continue
                pt = (row.get("PARTY_TYPE") or "").strip().upper()
                if pt in ("D", "1", "DEBTOR") and fn not in debtors:
                    debtors[fn] = dict(row)
                elif pt in ("S", "2", "SECURED", "SP") and fn not in secured:
                    secured[fn] = dict(row)

        return debtors, secured
