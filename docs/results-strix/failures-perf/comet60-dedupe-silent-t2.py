def dedupe(items):
    seen = set()
    return [item for item in items if not (item in seen or seen.add(item))]