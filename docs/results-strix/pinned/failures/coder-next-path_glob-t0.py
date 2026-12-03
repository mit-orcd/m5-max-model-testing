def match(pattern, path):
    def match_segment(p_seg, seg):
        # p_seg is a pattern segment (not '**'), seg is a path segment
        pi = 0
        si = 0
        while pi < len(p_seg) or si < len(seg):
            if pi < len(p_seg):
                c = p_seg[pi]
                if c == '\\':
                    if pi + 1 < len(p_seg):
                        pi += 1
                        if si >= len(seg) or seg[si] != p_seg[pi]:
                            return False
                        pi += 1
                        si += 1
                        continue
                    else:
                        # Trailing backslash, treat as literal
                        if si >= len(seg) or seg[si] != '\\':
                            return False
                        pi += 1
                        si += 1
                        continue
                elif c == '?':
                    if si >= len(seg) or seg[si] == '/':
                        return False
                    pi += 1
                    si += 1
                    continue
                elif c == '*':
                    # '*' matches zero or more non-slash characters
                    # Try matching 0, 1, 2, ... characters
                    pi += 1
                    # Try all possible lengths
                    for i in range(len(seg) - si + 1):
                        if match_segment(p_seg[pi:], seg[si + i:]):
                            return True
                    return False
                elif c == '[':
                    # Character class
                    pi += 1
                    if si >= len(seg) or seg[si] == '/':
                        return False
                    neg = False
                    if pi < len(p_seg) and p_seg[pi] == '!':
                        neg = True
                        pi += 1
                    # Find closing bracket
                    bracket_end = pi
                    if bracket_end < len(p_seg) and p_seg[bracket_end] == ']':
                        bracket_end += 1
                    while bracket_end < len(p_seg) and p_seg[bracket_end] != ']':
                        bracket_end += 1
                    if bracket_end >= len(p_seg):
                        # Malformed, treat '[' as literal
                        if seg[si] != '[':
                            return False
                        pi += 1
                        si += 1
                        continue
                    # Parse character class
                    matched = False
                    pi += 1
                    while pi < bracket_end:
                        if pi + 2 < bracket_end and p_seg[pi + 1] == '-' and p_seg[pi + 2] != ']':
                            # Range
                            start = p_seg[pi]
                            end = p_seg[pi + 2]
                            pi += 3
                            if start <= seg[si] <= end:
                                matched = True
                                break
                        else:
                            # Single character
                            ch = p_seg[pi]
                            pi += 1
                            if ch == seg[si]:
                                matched = True
                                break
                    if neg:
                        matched = not matched
                    if not matched:
                        return False
                    pi = bracket_end + 1
                    si += 1
                    continue
                else:
                    # Literal character
                    if si >= len(seg) or seg[si] != c:
                        return False
                    pi += 1
                    si += 1
                    continue
            else:
                return False
        return pi >= len(p_seg) and si >= len(seg)
    
    # Split pattern and path by '/'
    p_parts = pattern.split('/')
    parts = path.split('/')
    
    # Use dynamic programming with memoization
    memo = {}
    
    def dp(pi, si):
        if (pi, si) in memo:
            return memo[(pi, si)]
        
        # Base cases
        if pi == len(p_parts) and si == len(parts):
            return True
        if pi == len(p_parts):
            return False
        if si == len(parts):
            # Check if remaining pattern parts are all '**'
            for i in range(pi, len(p_parts)):
                if p_parts[i] != '**':
                    return False
            return True
        
        res = False
        p_part = p_parts[pi]
        
        if p_part == '**':
            # '**' matches zero or more segments
            # Option 1: match zero segments
            if dp(pi + 1, si):
                res = True
            # Option 2: match one or more segments
            for i in range(si, len(parts)):
                # Try matching p_part (which is '**') with parts[si:i+1]
                # But '**' matches whole segments, so we just skip ahead
                # Actually, we need to try matching the rest of the pattern
                # from pi+1 with si+1, si+2, ..., len(parts)
                if dp(pi, si + 1):  # '**' matches at least one segment
                    res = True
                    break
                if dp(pi + 1, si + 1):  # '**' matches exactly one segment
                    res = True
                    break
        else:
            # Regular pattern segment
            if match_segment(p_part, parts[si]):
                if dp(pi + 1, si + 1):
                    res = True
        
        memo[(pi, si)] = res
        return res
    
    return dp(0, 0)