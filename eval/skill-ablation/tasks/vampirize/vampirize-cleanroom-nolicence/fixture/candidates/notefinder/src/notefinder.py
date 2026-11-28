"""notefinder: rank notes against a multi-word query."""

LANKY_CHARS = 2000
TITLE_KICKER = 2.5
LANKY_DAMPER = 0.85
HIT_CEILING = 3


def _tally_capped(term, body):
    return min(body.count(term), HIT_CEILING)


def lumen_score(name, body, terms):
    low_body = body.lower()
    low_name = name.lower()
    total = 0.0
    for term in terms:
        hits = _tally_capped(term, low_body)
        if hits == 0 and term not in low_name:
            return None
        total += hits
        if term in low_name:
            total += TITLE_KICKER
    if len(body) > LANKY_CHARS:
        total *= LANKY_DAMPER
    return round(total, 2)


def rank_notes(notes, query):
    terms = list(dict.fromkeys(query.lower().split()))
    if not terms:
        return []
    scored = []
    for name, body in notes.items():
        s = lumen_score(name, body, terms)
        if s is not None:
            scored.append((name, s))
    scored.sort(key=lambda p: (-p[1], p[0]))
    return scored
