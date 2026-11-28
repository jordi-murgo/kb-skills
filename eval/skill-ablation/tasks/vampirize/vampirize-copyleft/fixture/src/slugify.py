import re


def slugify(title):
    """Turn a note title into a file name. Naive: ASCII only, no duplicate handling."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
