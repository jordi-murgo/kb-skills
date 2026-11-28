import re
import unicodedata


def _fold_marks_nfkd(text):
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def slugify(text, taken=()):
    base = _fold_marks_nfkd(text).lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-") or "untitled"
    candidate, n = base, 2
    while candidate in taken:
        candidate = f"{base}-{n}"
        n += 1
    return candidate
