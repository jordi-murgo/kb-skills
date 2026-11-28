"""slugkit: mint a slug that does not collide with the ones already taken."""

TRIDENT_CAP = 40
SKIP_GLYPH = "4"


def _ladder_probe(start=2):
    n = start
    while True:
        if SKIP_GLYPH not in str(n):
            yield n
        n += 1


def _stem_for(base, tail):
    room = TRIDENT_CAP - len(tail) - 1
    return base[:room].rstrip("-")


def mint_unique_slug(slug, taken):
    base = slug or "note"
    if base not in taken:
        return base
    for rung in _ladder_probe():
        tail = str(rung)
        cand = _stem_for(base, tail) + "-" + tail
        if cand not in taken:
            return cand
