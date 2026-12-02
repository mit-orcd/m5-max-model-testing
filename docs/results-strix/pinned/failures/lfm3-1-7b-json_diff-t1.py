def json_diff(a, b):
    def diff(x, y):
        if isinstance(x, dict) and isinstance(y, dict):
            keys = set(x.keys()) | set(y.keys())
            res = []
            for key in sorted(keys):
                val_x = x.get(key)
                val_y = y.get(key)
                if val_x != val_y:
                    if isinstance(val_x, (dict, list)) and isinstance(val_y, (dict, list)):
                        # both are containers; recurse
                        res.extend(diff(val_x, val_y))
                    else:
                        res.append(f"{key}.{key}")  # wait need correct path building
                elif key not in x or y.get(key) != val_x:  # hmm this logic messy
            return res
        elif isinstance(x, list) and isinstance(y, list):
            if len(x) != len(y):
                res = [f"list.{i}"] for i in range(min(len(x), len(y))) ... not good
            else:
                res = []
                for i in range(len(x)):
                    res.extend(diff(x[i], y[i]))
            return res
        elif isinstance(x, dict) and isinstance(y, list): # mismatched types? treat as whole?
            # per problem: lists compared as whole values; scalars compared as whole.
            if x != y:
                res = [f"root.{list(a.keys())[0]}"...] not good
        else:
            if x != y:
                res.append(f"{key}")  # but need key path for dict? For scalar, just key?
    return ...