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
                # '*' matches zero or more chars but never '/'
                # In segment matching, '/' is already excluded by logic
                res = False
                for k in range(si, len(s_seg) + 1):
                    if solve(pi + 1, k):
                        res = True
                        break
            elif token_type == 'class':
                chars, ranges, negate = val
                if si < len(s_seg) and s_seg[si] != '/':
                    c = s_seg[si]
                    in_range = any(r[0] <= c <= r[1] for r in ranges)
                    in_set = c in chars
                    match_found = (in_set or in_range)
                    if negate: match_found = not match_found
                    if match_found:
                        res = solve(pi + 1, si + 1)
                    else:
                        res = False
                else:
                    res = False
            else:
                res = False
            
            memo[state] = res
            return res

        # Special handling for '*' in segment: it's actually 'glob_single' in our parser
        # but the prompt says '*' matches zero or more chars but never '/'.
        # Since we split by '/', '*' inside a segment is fine.
        # However, our parser treats '*' as 'glob_single'.
        # Let's refine 'glob_single' to be a true wildcard.
        
        # Re-implementing solve for 'glob_single' correctly:
        memo = {}
        def solve_v2(pi, si):
            if (pi, si) in memo: return memo[(pi, si)]
            if pi == len(p_seg): return si == len(s_seg)
            
            t, v = p_seg[pi]
            if t == 'lit':
                res = (si < len(s_seg) and s_seg[si] == v and solve_v2(pi+1, si+1))
            elif t == 'qmark':
                res = (si < len(s_seg) and s_seg[si] != '/' and solve_v2(pi+1, si+1))
            elif t == 'glob_single':
                res = False
                for k in range(si, len(s_seg) + 1):
                    if solve_v2(pi+1, k):
                        res = True
                        break
            elif t == 'class':
                chars, ranges, negate = v
                if si < len(s_seg) and s_seg[si] != '/':
                    c = s_seg[si]
                    match_found = (c in chars or any(r[0] <= c <= r[1] for r in ranges))
                    if negate: match_found = not match_found
                    res = match_found and solve_v2(pi+1, si+1)
                else: res = False
            else: res = False
            memo[(pi, si)] = res
            return res
        
        return solve_v2(0, 0)

    p_parts = parse_pattern(pattern)
    # Group consecutive '*' into a single 'glob_single' for efficiency
    # and handle '**' as a special segment-level token.
    # Actually, let's just process the pattern as a list of segments.
    
    # A better way: split pattern by '/' but keep track of '**'
    # We need to parse the pattern into "segment patterns" and "double star" markers.
    
    segments_p = []
    i = 0
    while i < len(p_parts):
        if p_parts[i][0] == 'glob_star':
            segments_p.append('**')
            i += 1
        else:
            # Collect tokens until next '**' or end
            seg = []
            while i < len(p_parts) and p_parts[i][0] != 'glob_star':
                seg.append(p_parts[i])
                i += 1
            segments_p.append(seg)

    path_segments = path.split('/')
    
    memo_path = {}

    def solve_path(pi, si):
        state = (pi, si)
        if state in memo_path: return memo_path[state]
        
        if pi == len(segments_p):
            return si == len(path_segments)
        
        curr_p = segments_p[pi]
        
        if curr_p == '**':
            # '**' matches zero or more segments
            # Try matching 0, 1, 2... segments
            for k in range(si, len(path_segments) + 1):
                if solve_path(pi + 1, k):
                    memo_path[state] = True
                    return True
            memo_path[state] = False
            return False
        else:
            # curr_p is a list of tokens for a single segment
            if si < len(path_segments):
                if match_segment(curr_p, path_segments[si]):
                    if solve_path(pi + 1, si + 1):
                        memo_path[state] = True
                        return True
            memo_path[state] = False
            return False

    return solve_path(0, 0)