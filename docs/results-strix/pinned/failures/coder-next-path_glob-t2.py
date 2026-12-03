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
                    # Try all possibilities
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
                        # No closing bracket, treat '[' as literal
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
    
    # Split pattern and path into segments
    p_parts = pattern.split('/')
    parts = path.split('/')
    
    # Use dynamic programming with memoization
    memo = {}
    
    def dp(pi, si):
        # pi: index in p_parts, si: index in parts
        if (pi, si) in memo:
            return memo[(pi, si)]
        
        # Base cases
        if pi == len(p_parts) and si == len(parts):
            memo[(pi, si)] = True
            return True
        if pi == len(p_parts):
            memo[(pi, si)] = False
            return False
        if si == len(parts):
            # Check if remaining pattern parts are all '**'
            for i in range(pi, len(p_parts)):
                if p_parts[i] != '**':
                    memo[(pi, si)] = False
                    return False
            memo[(pi, si)] = True
            return True
        
        p_part = p_parts[pi]
        
        if p_part == '**':
            # '**' matches zero or more segments
            # Option 1: match zero segments (skip '**')
            if dp(pi + 1, si):
                memo[(pi, si)] = True
                return True
            # Option 2: match one or more segments
            for k in range(si, len(parts)):
                if dp(pi, k + 1):
                    memo[(pi, si)] = True
                    return True
            memo[(pi, si)] = False
            return False
        else:
            # Regular segment pattern
            if match_segment(p_part, parts[si]):
                if dp(pi + 1, si + 1):
                    memo[(pi, si)] = True
                    return True
            memo[(pi, si)] = False
            return False
    
    return dp(0, 0)