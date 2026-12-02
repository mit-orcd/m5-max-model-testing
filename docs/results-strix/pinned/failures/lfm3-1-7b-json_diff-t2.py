def json_diff(a, b):
    def diff(x, y):
        if isinstance(x, dict) and isinstance(y, dict):
            keys = set(x.keys()) | set(y.keys())
            res = []
            for key in sorted(keys):
                val_x = x.get(key)
                val_y = y.get(key)
                if val_x != val_y:
                    res.append(f"{key}.{val_x} -> {val_y}" if val_x is not None else f"{key}.{val_y}")
                elif isinstance(val_x, (dict, list)) and isinstance(val_y, (dict, list)):
                    res.extend(diff(val_x, val_y))
                elif val_x != val_y:
                    res.append(f"{key}.{val_x} -> {val_y}" if val_x is not None else f"{key}.{val_y}")
            return res
        elif isinstance(x, dict) or isinstance(y, dict):
            # one side dict, other scalar? treat as different keys?
            pass
        else:
            # both scalars or lists: compare whole values
            if x != y:
                res = [f"{x} -> {y}" if x is not None else f"{y}"]
            else:
                res = []
        return res

    result = diff(a, b)
    # also need keys present only in one side?
    # The above covers differing values; but we need to add missing keys.
    # Let's handle separately: collect keys in a not in b and vice versa.
    all_keys = set()
    if isinstance(a, dict):
        all_keys.update(a.keys())
    if isinstance(b, dict):
        all_keys.update(b.keys())
    for k in sorted(all_keys):
        val_a = a.get(k) if isinstance(a, dict) else None
        val_b = b.get(k) if isinstance(b, dict) else None
        # Actually we need to handle missing keys: treat as different.
        # Simpler: after diff, add missing key entries where value is None vs something?
    return result