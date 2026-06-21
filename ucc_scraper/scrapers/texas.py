"""
Texas UCC Scraper
-----------------
Texas Secretary of State publishes UCC search at:
  https://www.sos.state.tx.us/ucc/index.shtml

The TX SOS UCC system (SOSDirect) requires a paid subscription ($1/search) for
full bulk queries. However, the SOS offers a UCC bulk data subscription service:
  https://www.sos.state.tx.us/corp/dataservices.shtml

If you have a SOSDirect account, set TEXAS_SOS_USER and TEXAS_SOS_PASS env vars.

Without credentials this scraper falls back to processing any manually downloaded
Texas bulk XML/CSV files passed via --tx-data-dir.

Texas bulk data file format: XML with <UCC_FILING> root, or pipe-delimited CSV
depending on the export format chosen.
"""

import csv
import logging
import os
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

from ..keywords import matches_construction_equipment
from ..models import UCCFiling
from .base import BaseStateScraper

logger = logging.getLogger(__name__)

BULK_DATA_URL = "https://www.sos.state.tx.us/corp/dataservices.shtml"
SEARCH_URL = "https://direct.sos.state.tx.us/ucc/ucc-search.asp"


def _parse_tx_date(val: str) -> date | None:
    val = (val or "").strip()
    for fmt in ("%Y%m%d", "%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


class TexasScraper(BaseStateScraper):
    state_abbr = "TX"
    state_name = "Texas"
    search_type = "bulk_only"

    def __init__(self, start_date: date, end_date: date, data_dir: str | None = None, **kw):
        super().__init__(start_date, end_date, **kw)
        self.data_dir = Path(data_dir) if data_dir else None

    def fetch_filings(self) -> Iterator[UCCFiling]:
        if not self.data_dir or not self.data_dir.exists():
            self.log_warning(
                "No --tx-data-dir provided.  "
                f"Order Texas bulk UCC data from:\n  {BULK_DATA_URL}\n"
                "Then re-run with --tx-data-dir pointing to the extracted folder."
            )
            return

        # Try XML format first, then CSV
        xml_files = list(self.data_dir.glob("*.xml")) + list(self.data_dir.glob("*.XML"))
        csv_files = list(self.data_dir.glob("*.csv")) + list(self.data_dir.glob("*.CSV")) + \
                    list(self.data_dir.glob("*.txt")) + list(self.data_dir.glob("*.TXT"))

        if xml_files:
            yield from self._process_xml(xml_files[0])
        elif csv_files:
            yield from self._process_csv(csv_files[0])
        else:
            self.log_warning("No XML or CSV files found in TX data directory.")

    def _process_xml(self, path: Path) -> Iterator[UCCFiling]:
        self.log_info(f"Parsing Texas XML: {path}")
        try:
            tree = ET.parse(path)
            root = tree.getroot()
        except ET.ParseError as e:
            self.log_warning(f"XML parse error: {e}")
            return

        ns = {"": ""}
        for filing_el in root.iter("UCC_FILING"):
            fd_str = filing_el.findtext("FILE_DATE") or filing_el.findtext("FILING_DATE") or ""
            fd = _parse_tx_date(fd_str)
            if not fd or not (self.start_date <= fd <= self.end_date):
                continue

            collateral = filing_el.findtext("COLLATERAL") or filing_el.findtext("COLLATERAL_DESC") or ""
            matched = matches_construction_equipment(collateral)
            if not matched:
                continue

            yield UCCFiling(
                filing_number=filing_el.findtext("FILE_NUM") or filing_el.findtext("FILING_NUMBER") or "",
                filing_date=fd,
                lapse_date=_parse_tx_date(filing_el.findtext("LAPSE_DATE") or ""),
                filing_type=filing_el.findtext("FILE_TYPE") or filing_el.findtext("FILING_TYPE") or "",
                debtor_name=filing_el.findtext("DEBTOR_NAME") or "",
                debtor_address=filing_el.findtext("DEBTOR_ADDR1") or "",
                debtor_city=filing_el.findtext("DEBTOR_CITY") or "",
                debtor_state=filing_el.findtext("DEBTOR_STATE") or "TX",
                debtor_zip=filing_el.findtext("DEBTOR_ZIP") or "",
                secured_party_name=filing_el.findtext("SECURED_NAME") or filing_el.findtext("SP_NAME") or "",
                secured_party_address=filing_el.findtext("SECURED_ADDR1") or "",
                collateral_description=collateral,
                source_state="TX",
                source_url=BULK_DATA_URL,
                matched_keywords=matched,
            )

    def _process_csv(self, path: Path) -> Iterator[UCCFiling]:
        self.log_info(f"Parsing Texas CSV: {path}")
        with open(path, encoding="latin-1", errors="replace") as f:
            # Detect delimiter
            sample = f.read(2048)
            f.seek(0)
            delimiter = "|" if sample.count("|") > sample.count(",") else ","
            reader = csv.DictReader(f, delimiter=delimiter)
            for row in reader:
                fd_val = row.get("FILE_DATE") or row.get("FILING_DATE") or ""
                fd = _parse_tx_date(fd_val)
                if not fd or not (self.start_date <= fd <= self.end_date):
                    continue

                collateral = row.get("COLLATERAL") or row.get("COLLATERAL_DESC") or row.get("COLLATERAL_TEXT") or ""
                matched = matches_construction_equipment(collateral)
                if not matched:
                    continue

                yield UCCFiling(
                    filing_number=row.get("FILE_NUM") or row.get("FILING_NUMBER") or "",
                    filing_date=fd,
                    lapse_date=_parse_tx_date(row.get("LAPSE_DATE") or ""),
                    filing_type=row.get("FILE_TYPE") or row.get("FILING_TYPE") or "",
                    debtor_name=row.get("DEBTOR_NAME") or "",
                    debtor_address=row.get("DEBTOR_ADDR1") or row.get("DEBTOR_ADDRESS") or "",
                    debtor_city=row.get("DEBTOR_CITY") or "",
                    debtor_state=row.get("DEBTOR_STATE") or "TX",
                    debtor_zip=row.get("DEBTOR_ZIP") or "",
                    secured_party_name=row.get("SECURED_NAME") or row.get("SP_NAME") or "",
                    secured_party_address=row.get("SECURED_ADDR1") or "",
                    collateral_description=collateral,
                    source_state="TX",
                    source_url=BULK_DATA_URL,
                    matched_keywords=matched,
                )
