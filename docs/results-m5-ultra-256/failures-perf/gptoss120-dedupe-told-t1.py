def dedupe(items):
    """
    Return a new list containing the items from `items` with duplicates removed,
    preserving the original order and keeping the first occurrence of each item.
    All items are assumed to be hashable.
    """
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result