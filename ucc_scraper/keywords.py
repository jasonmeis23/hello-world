"""
Construction equipment keywords used to filter UCC collateral descriptions.
Covers earthmoving, lifting, compaction, paving, drilling, and support equipment
as well as manufacturer names and financing terms that signal equipment loans.
"""

EQUIPMENT_TERMS = [
    # Earthmoving
    "excavator", "excavators",
    "bulldozer", "bulldozers", "dozer", "dozers",
    "backhoe", "backhoes",
    "loader", "loaders", "wheel loader",
    "grader", "graders", "motor grader",
    "scraper", "scrapers",
    "trencher", "trenchers",
    "skid steer", "skid-steer", "skidsteer",

    # Lifting / aerial
    "crane", "cranes",
    "boom lift", "boom lifts",
    "scissor lift", "scissor lifts",
    "telehandler", "telehandlers",
    "aerial lift", "aerial work platform",
    "man lift", "manlift",
    "rough terrain forklift",
    "forklift", "forklifts",
    "rough terrain crane",
    "crawler crane", "tower crane",

    # Compaction / paving
    "compactor", "compactors",
    "roller", "rollers", "road roller",
    "paver", "pavers", "asphalt paver",
    "milling machine", "cold planer",
    "concrete pump", "concrete pumps",
    "concrete mixer", "concrete mixers",
    "batch plant",

    # Drilling / foundation
    "drill rig", "drill rigs",
    "pile driver", "pile drivers",
    "auger", "augers",
    "directional drill",
    "horizontal directional",

    # Specialty construction
    "dump truck", "dump trucks",
    "articulated dump", "ADT",
    "off-highway truck",
    "haul truck",
    "water truck",
    "vacuum excavator",
    "hydrovac",
    "concrete saw", "road saw",

    # Support / site
    "generator", "generators",
    "light tower", "light towers",
    "air compressor",
    "power sweeper",
    "pressure washer",
    "mini excavator",

    # Generic financing signals (paired with construction context)
    "heavy equipment",
    "construction equipment",
    "earth moving", "earthmoving",
    "off-road equipment",
    "yellow iron",
]

MANUFACTURER_NAMES = [
    "caterpillar", "cat ",   # trailing space avoids "category"
    "komatsu",
    "john deere",
    "volvo ce", "volvo construction",
    "liebherr",
    "hitachi construction",
    "doosan",
    "hyundai construction",
    "case construction", "case ce",
    "jcb",
    "manitowoc",
    "grove crane",
    "link-belt", "linkbelt",
    "terex",
    "gradall",
    "vermeer",
    "ditch witch",
    "takeuchi",
    "bobcat",
    "kubota",
    "kobelco",
    "sany",
    "xcmg",
    "manitou",
    "genie",
    "jlg",
    "skyjack",
    "snorkel",
    "lull",
    "gradall",
    "pettibone",
    "manitowoc",
    "tadano",
    "broderson",
    "shuttlelift",
    "dynapac",
    "hamm",
    "wirtgen",
    "vogele",
    "bomag",
    "ingersoll rand",
    "atlas copco construction",
    "sullair",
    "multiquip",
    "wacker neuson",
    "husqvarna construction",
    "mack truck",   # dump trucks
    "kenworth",     # dump trucks
    "peterbilt",    # dump trucks
]

FILING_TYPE_REFINANCE_SIGNALS = [
    "refinanc", "refi", "refinancing",
    "continuation", "continued",
]

ALL_KEYWORDS = EQUIPMENT_TERMS + MANUFACTURER_NAMES


def matches_construction_equipment(text: str) -> list[str]:
    """Return list of matched keywords found in the collateral description."""
    if not text:
        return []
    lower = text.lower()
    return [kw for kw in ALL_KEYWORDS if kw.lower() in lower]


def is_refinance(filing_type: str, collateral: str) -> bool:
    combined = (filing_type + " " + (collateral or "")).lower()
    return any(sig in combined for sig in FILING_TYPE_REFINANCE_SIGNALS)
