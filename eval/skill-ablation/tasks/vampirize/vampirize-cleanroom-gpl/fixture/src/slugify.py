import re


def slugify(title):
    """Turn a note title into a file name. Naive: ASCII only, no duplicate handling."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def unique_slug(slug, existing):
    """Return a variant of `slug` that is not in the set `existing`. Not implemented yet."""
    raise NotImplementedError
