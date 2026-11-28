def search(notes, query):
    """Substring search over note texts. Returns names of matching notes."""
    q = query.lower()
    return [name for name, text in notes.items() if q in text.lower()]
