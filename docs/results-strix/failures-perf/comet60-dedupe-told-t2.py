def dedupe(items):
    seen = set()
    seen_add = seen.add
    return [item for item in items if not (item in seen or seen_add(item))]