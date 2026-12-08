def dedupe(items):
    """
    Return a new list containing the items from the input iterable with duplicates removed.
    Only the first occurrence of each hashable item is kept, preserving the original order.
    """
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result