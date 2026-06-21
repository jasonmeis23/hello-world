import csv
import json
import logging
from pathlib import Path
from typing import Sequence

from .models import UCCFiling

logger = logging.getLogger(__name__)

CSV_FIELDS = [
    "filing_number",
    "filing_date",
    "lapse_date",
    "filing_type",
    "debtor_name",
    "debtor_address",
    "debtor_city",
    "debtor_state",
    "debtor_zip",
    "secured_party_name",
    "secured_party_address",
    "collateral_description",
    "source_state",
    "source_url",
    "matched_keywords",
]


def write_csv(filings: Sequence[UCCFiling], output_path: str | Path) -> int:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for filing in filings:
            writer.writerow(filing.to_dict())
            count += 1
    logger.info("Wrote %d records to %s", count, output_path)
    return count


def write_jsonl(filings: Sequence[UCCFiling], output_path: str | Path) -> int:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with open(output_path, "w", encoding="utf-8") as f:
        for filing in filings:
            f.write(json.dumps(filing.to_dict(), default=str) + "\n")
            count += 1
    logger.info("Wrote %d records to %s", count, output_path)
    return count


def deduplicate(filings: list[UCCFiling]) -> list[UCCFiling]:
    """Remove exact filing_number+source_state duplicates, keeping first occurrence."""
    seen: set[tuple] = set()
    result = []
    for f in filings:
        key = (f.source_state, f.filing_number)
        if key not in seen:
            seen.add(key)
            result.append(f)
    return result
