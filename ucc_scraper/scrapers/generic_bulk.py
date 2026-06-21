"""
Generic Bulk UCC File Processor
--------------------------------
Handles bulk data files from states that don't yet have a dedicated scraper.
Supports common formats:
  - Pipe-delimited flat files (most state SOS exports)
  - Tab-delimited flat files
  - CSV with headers
  - XML with <UCC_FILING> elements

Auto-detects column names from headers or falls back to positional guessing.

Usage:
  GenericBulkScraper(start, end, state_abbr="GA", data_path="/path/to/file.txt")
"""

import csv
import logging
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

from ..keywords import matches_construction_equipment
from ..models import UCCFiling
from .base import BaseStateScraper

logger = logging.getLogger(__name__)

# Column name synonyms — maps canonical name -> possible header values
COL_MAP = {
    "filing_number": ["file_num", "filing_number", "file_number", "ucc_number", "doc_number", "efile_number"],
    "file_date": ["file_date", "filing_date", "date_filed", "filedate", "filed"],
    "lapse_date": ["lapse_date", "exp_date", "expiration_date", "lapsedate"],
    "file_type": ["file_type", "filing_type", "trans_code", "type"],
    "debtor_name": ["debtor_name", "debtor", "name", "org_name", "ind_name"],
    "debtor_addr": ["debtor_addr1", "debtor_address", "addr1", "street_address"],
    "debtor_city": ["debtor_city", "city"],
    "debtor_state": ["debtor_state", "state"],
    "debtor_zip": ["debtor_zip", "zip", "postal_code", "zip_code"],
    "sp_name": ["secured_name", "sp_name", "secured_party", "sec_party_name", "spc_name"],
    "sp_addr": ["secured_addr1", "sp_addr1", "sp_address"],
    "collateral": ["collateral", "collateral_desc", "collateral_text", "col_desc", "collateral_description"],
}


def _resolve_col(headers: list[str], canonical: str) -> str | None:
    lower = [h.lower().strip() for h in headers]
    for synonym in COL_MAP.get(canonical, []):
        if synonym in lower:
            return headers[lower.index(synonym)]
    return None


def _parse_date(val: str) -> date | None:
    val = (val or "").strip()
    for fmt in ("%Y%m%d", "%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(val, fmt).date()
        except ValueError:
            continue
    return None


class GenericBulkScraper(BaseStateScraper):
    state_abbr = "XX"
    state_name = "Generic"
    search_type = "bulk_only"

    def __init__(
        self,
        start_date: date,
        end_date: date,
        state_abbr: str = "XX",
        data_path: str | None = None,
        **kw,
    ):
        super().__init__(start_date, end_date, **kw)
        self.state_abbr = state_abbr.upper()
        self.data_path = Path(data_path) if data_path else None

    def fetch_filings(self) -> Iterator[UCCFiling]:
        if not self.data_path or not self.data_path.exists():
            self.log_warning("No data file provided for generic bulk processor.")
            return

        suffix = self.data_path.suffix.lower()
        if suffix in (".xml",):
            yield from self._process_xml()
        else:
            yield from self._process_flat()

    def _process_flat(self) -> Iterator[UCCFiling]:
        self.log_info(f"Processing flat file: {self.data_path}")
        with open(self.data_path, encoding="latin-1", errors="replace") as f:
            sample = f.read(4096)
            f.seek(0)
            if sample.count("|") > sample.count("\t") and sample.count("|") > sample.count(","):
                delimiter = "|"
            elif sample.count("\t") > sample.count(","):
                delimiter = "\t"
            else:
                delimiter = ","

            reader = csv.DictReader(f, delimiter=delimiter)
            if not reader.fieldnames:
                self.log_warning("Could not detect headers in flat file.")
                return

            headers = list(reader.fieldnames)
            col = {k: _resolve_col(headers, k) for k in COL_MAP}

            for row in reader:
                fd = _parse_date(row.get(col["file_date"] or "", ""))
                if not fd or not (self.start_date <= fd <= self.end_date):
                    continue

                collateral = row.get(col["collateral"] or "", "") or ""
                matched = matches_construction_equipment(collateral)
                if not matched:
                    continue

                yield UCCFiling(
                    filing_number=row.get(col["filing_number"] or "", "") or "",
                    filing_date=fd,
                    lapse_date=_parse_date(row.get(col["lapse_date"] or "", "") or ""),
                    filing_type=row.get(col["file_type"] or "", "") or "",
                    debtor_name=row.get(col["debtor_name"] or "", "") or "",
                    debtor_address=row.get(col["debtor_addr"] or "", "") or "",
                    debtor_city=row.get(col["debtor_city"] or "", "") or "",
                    debtor_state=row.get(col["debtor_state"] or "", "") or self.state_abbr,
                    debtor_zip=row.get(col["debtor_zip"] or "", "") or "",
                    secured_party_name=row.get(col["sp_name"] or "", "") or "",
                    secured_party_address=row.get(col["sp_addr"] or "", "") or "",
                    collateral_description=collateral,
                    source_state=self.state_abbr,
                    matched_keywords=matched,
                )

    def _process_xml(self) -> Iterator[UCCFiling]:
        self.log_info(f"Processing XML file: {self.data_path}")
        try:
            tree = ET.parse(self.data_path)
            root = tree.getroot()
        except ET.ParseError as e:
            self.log_warning(f"XML parse error: {e}")
            return

        for el in root.iter():
            if el.tag.split("}")[-1].upper() not in ("UCC_FILING", "FILING", "RECORD"):
                continue

            def get(*names):
                for n in names:
                    v = el.findtext(n) or el.findtext(n.upper()) or el.findtext(n.lower())
                    if v:
                        return v.strip()
                return ""

            fd = _parse_date(get("FILE_DATE", "FILING_DATE", "DATE_FILED"))
            if not fd or not (self.start_date <= fd <= self.end_date):
                continue

            collateral = get("COLLATERAL", "COLLATERAL_DESC", "COLLATERAL_TEXT")
            matched = matches_construction_equipment(collateral)
            if not matched:
                continue

            yield UCCFiling(
                filing_number=get("FILE_NUM", "FILING_NUMBER", "DOC_NUMBER"),
                filing_date=fd,
                lapse_date=_parse_date(get("LAPSE_DATE", "EXP_DATE")),
                filing_type=get("FILE_TYPE", "FILING_TYPE", "TRANS_CODE"),
                debtor_name=get("DEBTOR_NAME", "DEBTOR"),
                debtor_address=get("DEBTOR_ADDR1", "DEBTOR_ADDRESS"),
                debtor_city=get("DEBTOR_CITY", "CITY"),
                debtor_state=get("DEBTOR_STATE", "STATE") or self.state_abbr,
                debtor_zip=get("DEBTOR_ZIP", "ZIP"),
                secured_party_name=get("SECURED_NAME", "SP_NAME", "SECURED_PARTY"),
                secured_party_address=get("SECURED_ADDR1", "SP_ADDRESS"),
                collateral_description=collateral,
                source_state=self.state_abbr,
                matched_keywords=matched,
            )
