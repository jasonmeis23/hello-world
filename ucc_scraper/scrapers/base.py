import time
import random
import logging
from abc import ABC, abstractmethod
from datetime import date, timedelta
from typing import Iterator

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..models import UCCFiling

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; UCC-Research-Bot/1.0; "
        "research purposes; contact: research@example.com)"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


def build_session(retries: int = 3, backoff: float = 1.0) -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=retries,
        backoff_factor=backoff,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    return session


class BaseStateScraper(ABC):
    state_abbr: str = ""
    state_name: str = ""
    search_type: str = ""  # "collateral_keyword" | "debtor_name" | "bulk_only"

    def __init__(self, start_date: date, end_date: date, delay: float = 1.5):
        self.start_date = start_date
        self.end_date = end_date
        self.delay = delay
        self.session = build_session()

    def polite_sleep(self):
        time.sleep(self.delay + random.uniform(0.0, 0.5))

    @abstractmethod
    def fetch_filings(self) -> Iterator[UCCFiling]:
        """Yield UCCFiling objects matching construction equipment criteria."""
        ...

    def log_info(self, msg: str):
        logger.info("[%s] %s", self.state_abbr, msg)

    def log_warning(self, msg: str):
        logger.warning("[%s] %s", self.state_abbr, msg)


def default_date_range(months: int = 12) -> tuple[date, date]:
    end = date.today()
    start = end - timedelta(days=months * 30)
    return start, end
