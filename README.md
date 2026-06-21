# UCC Construction Equipment Filings Dataset

Collects UCC-1 filings related to construction equipment purchases and
refinancing from US state Secretary of State bulk data files.

Output targets: CSV, JSON Lines, and **Airtable**.

---

## Quick Start

```bash
pip install -r requirements.txt

# Process Florida bulk data (free from FL SOS)
python -m ucc_scraper --fl-data-dir ./data/florida --output filings.csv

# Process any state's bulk file
python -m ucc_scraper --bulk-file ./data/georgia.txt --bulk-state GA --output filings.csv

# Push directly to Airtable
export AIRTABLE_PAT=patXXXXXXXXXXXXXX
export AIRTABLE_BASE_ID=appXXXXXXXXXXXXXX
python -m ucc_scraper \
  --fl-data-dir ./data/florida \
  --airtable \
  --airtable-setup          # creates the table schema on first run
```

## Data Sources

See **[DATA_SOURCES.md](DATA_SOURCES.md)** for a full guide on where to obtain
bulk UCC data files for each state, including free sources (Florida) and
commercial aggregators for all-50-states coverage.

## Output Schema

| Field | Description |
|-------|-------------|
| Filing Number | State UCC filing number |
| Filing Date | Date of original filing |
| Lapse Date | Date the lien expires (typically 5 years) |
| Filing Type | ORIGINAL, CONTINUATION, AMENDMENT, TERMINATION |
| Debtor Name | Company or individual who financed the equipment |
| Debtor Address / City / State / ZIP | Debtor contact info |
| Secured Party Name | Lender / financing company |
| Secured Party Address | Lender contact info |
| Collateral Description | Free-text equipment description |
| Matched Keywords | Which construction equipment keywords triggered the match |
| Source State | 2-letter state abbreviation |

## Supported States

| State | Scraper | Notes |
|-------|---------|-------|
| FL | `FloridaScraper` | Free bulk download |
| TX | `TexasScraper` | Subscription bulk data |
| IL | `IllinoisScraper` | Paid bulk file |
| CA | `CaliforniaScraper` | Contact SOS or use commercial vendor |
| MO | `MissouriScraper` | Call (573) 751-4936 to order bulk file |
| Any | `GenericBulkScraper` | Auto-detects CSV/pipe/tab/XML format |

## Airtable Integration

1. Create a Personal Access Token at https://airtable.com/create/tokens with
   `data.records:write` and `schema.bases:write` scopes on your target base.
2. Set `AIRTABLE_PAT` and `AIRTABLE_BASE_ID` environment variables.
3. Run with `--airtable --airtable-setup` on first run to create the table.

## Keywords

~80 construction equipment terms are defined in `ucc_scraper/keywords.py`,
covering earthmoving, lifting, compaction, paving, drilling, and major
manufacturer names (Caterpillar, Komatsu, John Deere, Volvo CE, JLG, Genie, etc.).
