def match(pattern, path):
    def parse_pattern(p):
        parts = []
        i = 0
        while i < len(p):
            char = p[i]
            if char == '\\':
                if i + 1 < len(p):
                    parts.append(('lit', p[i+1]))
                    i += 2
                else:
                    parts.append(('lit', '\\'))
                    i += 1
            elif char == '*':
                if i + 1 < len(p) and p[i+1] == '*':
                    parts.append(('glob_star', None))
                    i += 2
                else:
                    parts.append(('glob_single', None))
                    i += 1
            elif char == '?':
                parts.append(('qmark', None))
                i += 1
            elif char == '[':
                i += 1
                negate = False
                if i < len(p) and p[i] == '!':
                    negate = True
                    i += 1
                chars = set()
                ranges = []
                while i < len(p) and p[i] != ']':
                    if i + 2 < len(p) and p[i+1] == '-' and p[i+2] != ']':
                        ranges.append((p[i], p[i+2]))
                        i += 3
                    else:
                        chars.add(p[i])
                        i += 1
                if i < len(p) and p[i] == ']':
                    i += 1
                parts.append(('class', (chars, ranges, negate)))
            else:
                parts.append(('lit', char))
                i += 1
        return parts

    def match_segment(p_seg, s_seg):
        # p_seg is a list of tokens
        # s_seg is a string
        memo = {}

        def solve(pi, si):
            state = (pi, si)
            if state in memo: return memo[state]
            
            if pi == len(p_seg):
                return si == len(s_seg)
            
            token_type, val = p_seg[pi]
            
            if token_type == 'lit':
                if si < len(s_seg) and s_seg[si] == val:
                    res = solve(pi + 1, si + 1)
                else:
                    res = False
            elif token_type == 'qmark':
                if si < len(s_seg) and s_seg[si] != '/':
                    res = solve(pi + 1, si + 1)
                else:
                    res = False
            elif token_type == 'glob_single':
                if si < len(s_seg) and s_seg[si] != '/':
                    res = solve(pi + 1, si + 1)
                else:
                    res = False
            elif token_type == 'class':
                chars, ranges, negate = val
                if si < len(s_seg) and s_seg[si] != '/':
                    c = s_seg[si]
                    in_class = c in chars or any(r[0] <= c <= r[1] for r in ranges)
                    if (in_class and not negate) or (not in_class and negate):
                        res = solve(pi + 1, si + 1)
                    else:
                        res = False
                else:
                    res = False
            else:
                res = False
            
            memo[state] = res
            return res

        return solve(0, 0)

    # Split pattern and path into segments
    # Note: '**' is a special segment. We must handle it carefully.
    # We split by '/' but we must respect escapes.
    def split_segments(p):
        segs = []
        curr = []
        i = 0
        while i < len(p):
            if p[i] == '\\' and i + 1 < len(p):
                curr.append(p[i:i+2])
                i += 2
            elif p[i] == '/':
                segs.append(curr)
                curr = []
                i += 1
            else:
                curr.append(p[i])
                i += 1
        segs.append(curr)
        return segs

    p_segs_raw = split_segments(pattern)
    s_segs = path.split('/')
    
    # Convert pattern segments to token lists
    p_segs_tokens = []
    for seg in p_segs_raw:
        s = "".join(seg)
        # Check if segment is exactly '**'
        # We need to check if the raw characters represent '**'
        # A segment is '**' if it's two '*' tokens and no other chars
        # But the prompt says "A path segment that is exactly '**'"
        # This implies we look at the string representation.
        is_double_star = False
        if len(seg) == 2 and seg[0] == '*' and seg[1] == '*':
            is_double_star = True
        
        if is_double_star:
            p_segs_tokens.append(('glob_star', None))
        else:
            p_segs_tokens.append(parse_pattern(s))

    # DP for segment matching
    # dp[i][j] is True if pattern segments i..N match path segments j..M
    memo_glob = {}

    def solve_glob(pi, si):
        state = (pi, si)
        if state in memo_glob: return memo_glob[state]

        if pi == len(p_segs_tokens):
            return si == len(s_segs)

        token = p_segs_tokens[pi]

        if token[0] == 'glob_star':
            # Match zero or more segments
            for k in range(si, len(s_segs) + 1):
                if solve_glob(pi + 1, k):
                    memo_glob[state] = True
                    return True
            memo_glob[state] = False
            return False
        else:
            # Normal segment (list of tokens)
            if si < len(s_segs) and match_segment(token, s_segs[si]):
                res = solve_glob(pi + 1, si + 1)
                memo_glob[state] = res
                return res
            else:
                memo_glob[state] = False
                return False

    return solve_glob(0, 0)