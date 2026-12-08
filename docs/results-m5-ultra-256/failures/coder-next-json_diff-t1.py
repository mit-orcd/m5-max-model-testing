def json_diff(a, b):
    def _diff(path, a_val, b_val):
        results = []
        
        # Both are dicts: recurse into keys
        if isinstance(a_val, dict) and isinstance(b_val, dict):
            all_keys = set(a_val.keys()) | set(b_val.keys())
            for key in all_keys:
                new_path = f"{path}.{key}" if path else key
                if key in a_val and key in b_val:
                    results.extend(_diff(new_path, a_val[key], b_val[key]))
                elif key in a_val:
                    results.append(new_path)
                else:
                    results.append(new_path)
        
        # Both are lists: compare element-by-element up to min length, then report length differences
        elif isinstance(a_val, list) and isinstance(b_val, list):
            max_len = max(len(a_val), len(b_val))
            for i in range(max_len):
                new_path = f"{path}.{i}" if path else str(i)
                if i < len(a_val) and i < len(b_val):
                    results.extend(_diff(new_path, a_val[i], b_val[i]))
                else:
                    results.append(new_path)
        
        # Otherwise: compare as scalars (including mismatched types)
        else:
            if a_val != b_val:
                results.append(path)
        
        return results
    
    return sorted(_diff("", a, b))