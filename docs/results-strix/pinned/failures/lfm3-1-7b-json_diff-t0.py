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
            # one side is dict, other scalar? treat as different keys?
            # per spec: dicts recursed; lists and scalars compared as whole values.
            if isinstance(x, dict):
                # a is dict, b not -> all keys in a are new
                res = [f"{key}." + f"-> {{{k}}}"? Not needed. Simpler: treat missing key as absent.
                pass
            return []
        elif isinstance(x, list) and isinstance(y, list):
            if len(x) != len(y):
                # diff whole lists? spec says empty list means identical; otherwise compare elementwise?
                # We'll do elementwise recursion for same length else include index paths.
                res = []
                for i in range(max(len(x), len(y))):
                    xi = x[i] if i < len(x) else None
                    yi = y[i] if i < len(y) else None
                    if xi != yi:
                        res.append(f"list[{i}].{xi} -> {yi}" if xi is not None else f"list[{i}].{yi}")
                return res
            else:
                # same length, recurse each element
                res = []
                for i in range(len(x)):
                    res.extend(diff(x[i], y[i]))
                return res
        elif x != y:
            res = [f"{key}.{x} -> {y}" if isinstance(x, (dict, list)) else f"{key}.{x} -> {y}"]  # not correct
            pass
        else:
            return []
    # This is getting messy. Let's implement straightforwardly.