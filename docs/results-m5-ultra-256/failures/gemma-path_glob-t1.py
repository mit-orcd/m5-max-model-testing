```python
def match(pattern, path):
    def parse_pattern(p):
        parts = []
        i = 0
        while i < len(p):
            if p[i] == '\\':
                if i + 1 < len(p):
                    parts.append(('lit', p[i+1]))
                    i += 2
                else:
                    parts.append(('lit', '\\'))
                    i += 1
            elif p[i] == '[':
                i += 1
                negate = False
                if i < len(p) and p[i] == '!':
                    negate = True
                    i += 1
                chars = set()
                ranges = []
                while i < len(p) and p[i] != ']':
                    if i + 2 < len(p) and p[i+1] == '-':
                        ranges.append((p[i], p[i+2]))
                        i += 3
                    else:
                        chars.add(p[i])
                        i += 1
                if i < len(p): i += 1 # skip ']'
                
                def check_class(c):
                    if c in chars: return True
                    for low, high in ranges:
                        if low <= c <= high: return True
                    return False
                
                parts.append(('class', check_class, negate))
            elif p[i] == '*':
                if i + 1 < len(p) and p[i+1] == '*':
                    parts.append(('glob_star',))
                    i += 2
                else:
                    parts.append(('wildcard',))
                    i += 1
            elif p[i] == '?':
                parts.append(('question',))
                i += 1
            elif p[i] == '/':
                parts.append(('slash',))
                i += 1
            else:
                parts.append(('lit', p[i]))
                i += 1
        return parts

    def solve(p_idx, s_idx, segments, seg_idx):
        if p_idx == len(pattern_parts):
            return seg_idx == len(segments) and s_idx == 0

        part = pattern_parts[p_idx]
        
        if part[0] == 'glob_star':
            # Try matching zero or more segments
            # Case 1: Match zero segments
            if solve(p_idx + 1, 0, segments, seg_idx):
                return True
            # Case 2: Match one or more segments
            for next_seg_idx in range(seg_idx + 1, len(segments) + 1):
                # We need to handle the case where glob_star is at the end or followed by something
                # If followed by '/', the '/' is part of the structure.
                # But our segments are split by '/', so '**/' is handled by the structure.
                # However, the prompt says '**' matches zero or more whole segments.
                # Let'1s simplify: If we are at '**', we can consume 0 to N segments.
                pass
            
            # Let's use a more robust recursion for glob_star
            # We need to try matching current segment with the rest of the pattern
            # or skip current segment and stay in glob_star.
            # But 'glob_star' in our parser is '**'
            # If pattern is 'a/**/b', segments are ['a', 'b'] or ['a', 'x', 'y', 'b']
            # We need to match the segments list.
            return False # Placeholder

    # Redefining approach: split pattern and path into segments
    # A segment is a sequence of non-slash characters (and potentially **)
    
    def get_segments(p):
        # Returns a list of (type, value) where type is 'lit', 'wildcard', 'class', 'glob_star'
        # and value is relevant data.
        res = []
        i = 0
        while i < len(p):
            if p[i:i+2] == '**':
                res.append(('glob_star',))
                i += 2
            elif p[i] == '/':
                res.append(('slash',))
                i += 1
            elif p[i] == '\\':
                if i + 1 < len(p):
                    res.append(('lit', p[i+1]))
                    i += 2
                else:
                    res.append(('lit', '\\'))
                    i += += 1
            elif p[i] == '[':
                i += 1
                negate = False
                if i < len(p) and p[i] == '!':
                    negate = True
                    i += 1
                chars = set()
                ranges = []
                while i < len(p) and p[i] != ']':
                    if i + 2 < len(p) and p[i+1] == '-':
                        ranges.append((p[i], p[i+2]))
                        i += 3
                    else:
                        chars.add(p[i])
                        i += 1
                if i < len(p): i += 1
                def check_class(c, chars=chars, ranges=ranges):
                    if c in chars: return True
                    for low, high in ranges:
                        if low <= c <= high: return True
                    return False
                res.append(('class', check_class, negate))
            elif p[i] == '*':
                res.append(('wildcard',))
                i += 1
            elif p[i] == '?':
                res.append(('question',))
                i += 1
            else:
                res.append(('lit', p[i]))
                i += 1
        return res

    # Re-parsing based on segments
    # Pattern: a/**/b -> segments: ['a', '**', 'b']
    # Path: a/x/y/b -> segments: ['a', 'x', 'y', 'b']
    
    def split_into_units(p):
        units = []
        i = 0
        while i < len(p):
            if p[i:i+2] == '**':
                units.append(('glob_star',))
                i += 2
            elif p[i] == '/':
                units.append(('slash',))
                i += 1
            elif p[i] == '\\':
                if i+1 < len(p):
                    units.append(('lit', p[i+1]))
                    i += 2
                else:
                    units.append(('lit', '\\'))
                    i += 1
            elif p[i] == '[':
                i += 1
                negate = False
                if i < len(p) and p[i] == '!':
                    negate = True
                    i += 1
                chars = set()
                ranges = []
                while i < len(p) and p[i] != ']':
                    if i + 2 < len(p) and p[i+1] == '-':
                        ranges.append((p[i], p[i+2]))
                        i += 3
                    else:
                        chars.add(p[i])
                        i += 1
                if i < len(p): i += 1
                
                def make_checker(c_set, r_list):
                    def checker(c):
                        if c in c_set: return True
                        for low, high in r_list:
                            if low <= c <= high: return True
                        return False
                    return checker
                
                units.append(('class', make_checker(chars, ranges), negate))
            elif p[i] == '*':
                units.append(('wildcard',))
                i += 1
            elif p[i] == '?':
                units.append(('question',))
                i += 1
            else:
                units.append(('lit', p[i]))
                i += 1
        return units

    p_units = split_into_units(pattern)
    path_segments = path.split('/')
    
    # We need to group p_units into "segment-level" units and "slash" units
    # But since '/**/' is a single entity in terms of structure, we can treat
    # the pattern as a sequence of components.
    
    memo = {}

    def solve(u_idx, s_idx, seg_idx):
        state = (u_idx, s_idx, seg_idx)
        if state in memo: return memo[state]
        
        if u_idx == len(p_units):
            return seg_idx == len(path_segments) and s_idx == 0

        unit = p_units[u_idx]

        if unit[0] == 'slash':
            # If we have a slash, it must match the boundary.
            # If it's a trailing slash or leading slash, path_segments handles it.
            # In standard glob, 'a/' matches 'a/'.
            # If we are at the end of a segment:
            if s_idx == 0 and seg_idx < len(path_segments):
                # Current segment is empty (happens with leading slash or //)
                # But the problem says 'a/b' is segments ['a', 'b'].
                # Let's assume path 'a/' is ['a', '']
                res = solve(u_idx + 1, 0, seg_idx + 1)
                memo[state] = res
                return res
            elif s_idx > 0:
                # We are inside a segment. A slash in pattern can only match if s_idx == 0
                # Wait, the rules say: '*' and '?' and '[]' never match '/'.
                # So a slash in pattern MUST match a slash in path.
                # A slash in pattern can only appear when s_idx == 0.
                res = solve(u_idx + 1, 0, seg_idx) # This is tricky.
                # Let's refine:
                pass

        # Standardize: A slash in pattern MUST correspond to the transition between segments.
        # Let's pre-process pattern into "segment-regex-like" blocks.
        return False

    # Let's use a different approach:
    # 1. Parse pattern into a list of 'blocks'. Each block is either a 'slash' or a 'segment-matcher'.
    # 2. A 'segment-matcher' is a sequence of non-slash tokens.
    # 3. 'glob_star' is a special block.
    
    def get_blocks(p):
        blocks = []
        i = 0
        while i < len(p):
            if p[i:i+2] == '**':
                blocks.append(('glob_star',))
                i += 2
            elif p[i] == '/':
                blocks.append(('slash',))
                i += 1
            else:
                # A segment block
                seg_parts = []
                while i < len(p) and p[i:i+2] != '**' and p[i] != '/':
                    if p[i] == '\\':
                        if i + 1 < len(p):
                            seg_parts.append(('lit', p[i+1]))
                            i += 2
                        else:
                            seg_parts.append(('lit', '\\'))
                            i += 1
                    elif p[i] == '[':
                        i += 1
                        negate = False
                        if i < len(p) and p[i] == '!':
                            negate = True
                            i += 1
                        chars = set()
                        ranges = []
                        while i < len(p) and p[i] != ']':
                            if i + 2 < len(p) and p[i+1] == '-':
                                ranges.append((p[i], p[i+2]))
                                i += 3
                            else:
                                chars.add(p[i])
                                i += 1
                        if i < len(p): i += 1
                        def make_checker(c_set, r_list):
                            def checker(c):
                                if c in c_set: return True
                                for low, high in r_list:
                                    if low <= c <= high: return True
                                return False
                            return checker
                        seg_parts.append(('class', make_checker(chars, ranges), negate))
                    elif p[i] == '*':
                        seg_parts.append(('wildcard',))
                        i += 1
                    elif p[i] == '?':
                        seg_parts.append(('question',))
                        i += 1
                    else:
                        seg_parts.append(('lit', p[i]))
                        i += 1
                blocks.append(('segment', seg_parts))
        return blocks

    def match_segment(parts, seg_text):
        # Standard backtracking for segment matching
        memo_seg = {}
        def solve_seg(p_idx, s_idx):
            state = (p_idx, s_idx)
            if state in memo_seg: return memo_seg[state]
            
            if p_idx == len(parts):
                return s_idx == len(seg_text)
            
            p = parts[p_idx]
            if p[0] == 'lit':
                if s_idx < len(seg_text) and p[1] == seg_text[s_idx]:
                    res = solve_seg(p_idx + 1, s_idx + 1)
                else:
                    res = False
            elif p[0] == 'wildcard':
                res = False
                for k in range(s_idx, len(seg_text) + 1):
                    if solve_seg(p_idx + 1, k):
                        res = True
                        break
            elif p[0] == 'question':
                if s_idx < len(seg_text):
                    res = solve_seg(p_idx + 1, s_idx + 1)
                else:
                    res = False
            elif p[0] == 'class':
                if s_idx < len(seg_text):
                    if (p[1](seg_text[s_idx]) and not p[2]) or (not p[1](seg_text[s_idx]) and p[2]):
                        res = solve_seg(p_idx + 1, s_idx + 1)
                    else:
                        res = False
                else:
                    res = False
            else:
                res = False
            memo_seg[state] = res
            return res
        return solve_seg(0, 0)

    # Let's simplify: 
    # A pattern like 'a/**/b' consists of segments: ['a', '**', 'b']
    # A path like 'a/x/y/b' consists of segments: ['a', 'x', 'y', 'b']
    # The '/**/' matches zero or more segments.
    
    # 1. Split pattern into components (segments and slashes)
    # 2. Split path into segments by '/'
    
    pattern_units = []
    i = 0
    while i < len(pattern):
        if pattern[i:i+2] == '**':
            pattern_units.append(('glob_star',))
            i += 2
        elif pattern[i] == '/':
            pattern_units.append(('slash',))
            i += 1
        else:
            # Collect a segment
            seg_parts = []
            while i < len(pattern) and pattern[i:i+2] != '**' and pattern[i] != '/':
                if pattern[i] == '\\':
                    if i + 1 < len(pattern):
                        seg_parts.append(('lit', pattern[i+1]))
                        i += 2
                    else:
                        seg_parts.append(('lit', '\\'))
                        i += 1
                elif pattern[i] == '[':
                    i += 1
                    negate = False
                    if i < len(pattern) and pattern[i] == '!':
                        negate = True
                        i += 1
                    chars = set()
                    ranges = []
                    while i < len(pattern) and pattern[i] != ']':
                        if i + 2 < len(pattern) and pattern[i+1] == '-':
                            ranges.append((pattern[i], pattern[i+2]))
                            i += 3
                        else:
                            chars.add( willing_char := pattern[i] )
                            i += 1
                    if i < len(pattern): i += 1
                    
                    # We need to capture the logic for the class
                    # Since we can't define nested functions easily in a loop, 
                    # we'll store the components.
                    seg_parts.append(('class', set(chars), ranges, negate))
                elif pattern[i] == '*':
                    seg_parts.append(('wildcard',))
                    i += 1
                elif pattern[i] == '?':
                    seg_parts.append(('question',))
                    i += 1
                else:
                    seg_parts.append(('lit', pattern[i]))
                    i += 1
            pattern_units.append(('segment', seg_parts))
    
    path_segments = path.split('/')
    # If path is 'a/b/', path_segments is ['a', 'b', '']

    memo = {}

    def check_