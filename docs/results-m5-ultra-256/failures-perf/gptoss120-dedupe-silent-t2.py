def dedupe(items):
    """Return a new list with duplicates removed, keeping the first occurrence of each item.

    Args:
        items: An iterable of hashable items.

    Returns:
        A list containing the items from the original iterable with duplicates removed,
        preserving the original order of first occurrences.
    """
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result