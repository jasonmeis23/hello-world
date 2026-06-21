"""
Airtable Uploader
-----------------
Pushes UCCFiling records to an Airtable base via the Airtable REST API.

Required environment variables:
  AIRTABLE_PAT       - Personal Access Token (from airtable.com/create/tokens)
  AIRTABLE_BASE_ID   - Base ID starting with "app..." (from the base URL)
  AIRTABLE_TABLE     - Table name (default: "UCC Filings")

The Airtable table must have fields matching the schema below.  If the table
does not exist, create it with the fields listed in AIRTABLE_FIELDS.  The
easiest way is to create the base from the template in setup_airtable().

Rate limits: Airtable allows 5 requests/second.  This uploader batches 10
records per request (the API maximum) and sleeps between batches.
"""

import logging
import os
import time
from typing import Sequence

import requests

from .models import UCCFiling

logger = logging.getLogger(__name__)

AIRTABLE_API_BASE = "https://api.airtable.com/v0"
BATCH_SIZE = 10
RATE_LIMIT_SLEEP = 0.25  # seconds between batches (≤4 req/s to stay under limit)

# Maps UCCFiling field → Airtable field name
FIELD_MAP = {
    "filing_number": "Filing Number",
    "filing_date": "Filing Date",
    "lapse_date": "Lapse Date",
    "filing_type": "Filing Type",
    "debtor_name": "Debtor Name",
    "debtor_address": "Debtor Address",
    "debtor_city": "Debtor City",
    "debtor_state": "Debtor State",
    "debtor_zip": "Debtor ZIP",
    "secured_party_name": "Secured Party Name",
    "secured_party_address": "Secured Party Address",
    "collateral_description": "Collateral Description",
    "source_state": "Source State",
    "source_url": "Source URL",
    "matched_keywords": "Matched Keywords",
}

# Airtable field definitions (for table creation reference)
AIRTABLE_FIELDS = [
    {"name": "Filing Number", "type": "singleLineText"},
    {"name": "Filing Date", "type": "date", "options": {"dateFormat": {"name": "iso"}}},
    {"name": "Lapse Date", "type": "date", "options": {"dateFormat": {"name": "iso"}}},
    {"name": "Filing Type", "type": "singleLineText"},
    {"name": "Debtor Name", "type": "singleLineText"},
    {"name": "Debtor Address", "type": "singleLineText"},
    {"name": "Debtor City", "type": "singleLineText"},
    {"name": "Debtor State", "type": "singleLineText"},
    {"name": "Debtor ZIP", "type": "singleLineText"},
    {"name": "Secured Party Name", "type": "singleLineText"},
    {"name": "Secured Party Address", "type": "singleLineText"},
    {"name": "Collateral Description", "type": "multilineText"},
    {"name": "Source State", "type": "singleLineText"},
    {"name": "Source URL", "type": "url"},
    {"name": "Matched Keywords", "type": "singleLineText"},
]


def _get_credentials() -> tuple[str, str, str]:
    pat = os.environ.get("AIRTABLE_PAT", "")
    base_id = os.environ.get("AIRTABLE_BASE_ID", "")
    table = os.environ.get("AIRTABLE_TABLE", "UCC Filings")
    return pat, base_id, table


def _filing_to_record(filing: UCCFiling) -> dict:
    raw = filing.to_dict()
    fields = {}
    for key, label in FIELD_MAP.items():
        val = raw.get(key, "")
        if val:
            fields[label] = val
    return {"fields": fields}


def setup_airtable(pat: str, base_id: str, table_name: str = "UCC Filings") -> bool:
    """
    Create the UCC Filings table in the specified Airtable base with the
    correct field schema.  Safe to call even if the table already exists
    (will fail gracefully).
    """
    url = f"https://api.airtable.com/v0/meta/bases/{base_id}/tables"
    headers = {
        "Authorization": f"Bearer {pat}",
        "Content-Type": "application/json",
    }
    payload = {
        "name": table_name,
        "description": "UCC-1 filings related to construction equipment purchases and refinancing",
        "fields": AIRTABLE_FIELDS,
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    if resp.status_code == 200:
        logger.info("Created Airtable table '%s' in base %s", table_name, base_id)
        return True
    elif resp.status_code == 422 and "already exists" in resp.text.lower():
        logger.info("Table '%s' already exists — skipping creation.", table_name)
        return True
    else:
        logger.error(
            "Failed to create Airtable table: %s %s", resp.status_code, resp.text
        )
        return False


def upload_to_airtable(
    filings: Sequence[UCCFiling],
    pat: str | None = None,
    base_id: str | None = None,
    table_name: str | None = None,
) -> int:
    """
    Upload filings to Airtable in batches.
    Returns the number of records successfully created.

    Credentials fall back to environment variables if not passed directly.
    """
    _pat, _base_id, _table = _get_credentials()
    pat = pat or _pat
    base_id = base_id or _base_id
    table_name = table_name or _table

    if not pat:
        raise ValueError(
            "No Airtable PAT provided.  Set AIRTABLE_PAT environment variable or "
            "pass pat= to upload_to_airtable()."
        )
    if not base_id:
        raise ValueError(
            "No Airtable base ID provided.  Set AIRTABLE_BASE_ID environment variable."
        )

    url = f"{AIRTABLE_API_BASE}/{base_id}/{requests.utils.quote(table_name, safe='')}"
    headers = {
        "Authorization": f"Bearer {pat}",
        "Content-Type": "application/json",
    }

    total_created = 0
    batch: list[dict] = []

    def flush():
        nonlocal total_created
        if not batch:
            return
        resp = requests.post(url, headers=headers, json={"records": batch}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        total_created += len(data.get("records", []))
        batch.clear()
        time.sleep(RATE_LIMIT_SLEEP)

    for filing in filings:
        batch.append(_filing_to_record(filing))
        if len(batch) >= BATCH_SIZE:
            flush()

    flush()
    logger.info("Uploaded %d records to Airtable base %s / table '%s'", total_created, base_id, table_name)
    return total_created
