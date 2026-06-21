"""
California UCC Scraper
-----------------------
California Secretary of State UCC search:
  https://businesssearch.sos.ca.gov/

CA SOS does NOT offer a public bulk data download for UCC filings.
The California UCC system (iLIEN-based) charges $1 per search and does not
allow collateral keyword searching without a paid account.

**Best path for California**: Use a commercial data provider (CT Lien Solutions,
UCC Direct, LexisNexis) which already aggregates CA UCC data.

If you have a California SOS UCC data extract (available from CA SOS on request
for data research purposes), place the files in a directory and use
GenericBulkScraper with state_abbr="CA".

This stub class emits an informational warning and yields nothing.
"""

import logging
from datetime import date
from typing import Iterator

from ..models import UCCFiling
from .base import BaseStateScraper

logger = logging.getLogger(__name__)


class CaliforniaScraper(BaseStateScraper):
    state_abbr = "CA"
    state_name = "California"
    search_type = "bulk_only"

    SEARCH_URL = "https://businesssearch.sos.ca.gov/"
    BULK_REQUEST_INFO = (
        "California does not offer self-serve bulk UCC downloads.  "
        "Contact the CA SOS Business Programs Division at (916) 657-5448 "
        "to inquire about data research files, or use a commercial aggregator."
    )

    def __init__(self, start_date: date, end_date: date, data_dir: str | None = None, **kw):
        super().__init__(start_date, end_date, **kw)
        self.data_dir = data_dir

    def fetch_filings(self) -> Iterator[UCCFiling]:
        if not self.data_dir:
            self.log_warning(self.BULK_REQUEST_INFO)
            return

        # If the user has obtained CA data, fall back to the generic processor
        from .generic_bulk import GenericBulkScraper
        from pathlib import Path
        import glob as _glob

        data_path = Path(self.data_dir)
        files = list(data_path.glob("*.txt")) + list(data_path.glob("*.csv")) + \
                list(data_path.glob("*.xml"))
        for f in files:
            scraper = GenericBulkScraper(
                self.start_date, self.end_date, state_abbr="CA", data_path=str(f)
            )
            yield from scraper.fetch_filings()
