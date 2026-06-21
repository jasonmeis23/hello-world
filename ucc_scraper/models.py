from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class UCCFiling:
    filing_number: str
    filing_date: Optional[date]
    lapse_date: Optional[date]
    filing_type: str                 # ORIGINAL, CONTINUATION, AMENDMENT, TERMINATION
    debtor_name: str
    debtor_address: Optional[str]
    debtor_city: Optional[str]
    debtor_state: Optional[str]
    debtor_zip: Optional[str]
    secured_party_name: Optional[str]
    secured_party_address: Optional[str]
    collateral_description: Optional[str]
    source_state: str                # 2-letter state abbreviation
    source_url: Optional[str] = None
    matched_keywords: list[str] = field(default_factory=list)
    raw_data: Optional[dict] = None

    def to_dict(self) -> dict:
        return {
            "filing_number": self.filing_number,
            "filing_date": self.filing_date.isoformat() if self.filing_date else "",
            "lapse_date": self.lapse_date.isoformat() if self.lapse_date else "",
            "filing_type": self.filing_type,
            "debtor_name": self.debtor_name,
            "debtor_address": self.debtor_address or "",
            "debtor_city": self.debtor_city or "",
            "debtor_state": self.debtor_state or "",
            "debtor_zip": self.debtor_zip or "",
            "secured_party_name": self.secured_party_name or "",
            "secured_party_address": self.secured_party_address or "",
            "collateral_description": self.collateral_description or "",
            "source_state": self.source_state,
            "source_url": self.source_url or "",
            "matched_keywords": "|".join(self.matched_keywords),
        }
