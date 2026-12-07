def dedupe(items):
    """
    Return a new list containing the items from the input iterable with duplicates removed.
    The first occurrence of each item is kept and the original order is preserved.
    All items must be hashable.
    """
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result