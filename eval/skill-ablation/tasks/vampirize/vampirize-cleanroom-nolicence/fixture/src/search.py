def search(notes, query):
    """Substring search over note texts. Returns names of matching notes."""
    q = query.lower()
    return [name for name, text in notes.items() if q in text.lower()]


def ranked_search(notes, query):
    """Ranked search over note texts: returns a list of (name, score). Not implemented yet."""
    raise NotImplementedError
