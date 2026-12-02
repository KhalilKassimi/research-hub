import re
import unicodedata
from typing import List, Optional

_DOI_PREFIX = re.compile(r"^(https?://)?(dx\.)?doi\.org/|^doi:\s*", re.IGNORECASE)
STOPWORDS = {
    "the", "a", "an", "of", "and", "or", "in", "on", "for", "to", "with", "by", "at", "from",
    "le", "la", "les", "de", "des", "du", "et", "ou", "en", "un", "une", "pour", "dans", "sur", "au", "aux", "par",
}


def normalize_doi(doi: Optional[str]) -> Optional[str]:
    if not doi:
        return None
    d = _DOI_PREFIX.sub("", doi.strip()).strip().lower()
    return d if d.startswith("10.") else None


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def normalize_title(title: str) -> str:
    t = strip_accents(title or "").lower()
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def tokens(text: str) -> List[str]:
    return [t for t in normalize_title(text).split() if len(t) > 1 and t not in STOPWORDS]


def stem(token: str) -> str:
    """Very light plural folding shared by FR and EN: énergies/énergie, eaux/eau, systems/system."""
    if len(token) > 3 and token[-1] in "sx" and not token.endswith("ss"):
        return token[:-1]
    return token


def stems(text: str) -> List[str]:
    return [stem(t) for t in tokens(text)]
