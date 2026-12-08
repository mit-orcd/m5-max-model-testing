def dedupe(items):
    """Return a new list with duplicates removed, preserving first occurrence order."""
    return list(dict.fromkeys(items))