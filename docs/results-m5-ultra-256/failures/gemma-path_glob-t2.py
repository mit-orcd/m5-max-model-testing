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
                if i < len(p): i += 1  # skip ']'
                
                def check_class(c, chars=chars, ranges=ranges, negate=negate):
                    for r_start, r_end in ranges:
                        if r_start <= c <= r_end: return True
                    return c in chars

                parts.append(('class', check_class))
            elif p[i] == '*':
                if i + 1 < len(p) and p[i+1] == '*':
                    parts.append(('glob_seg', True))
                    i += 2
                else:
                    parts.append(('glob_char', False))
                    i += 1
            elif p[i] == '?':
                parts.append(('glob_char', True))
                i += 1
            elif p[i] == '/':
                parts.append(('sep', '/'))
                i += 1
            else:
                parts.append(('lit', p[i]))
                i += 1
        return parts

    def solve(p_idx, s_idx, pattern_parts, path_segments):
        if p_idx == len(pattern_parts):
            return s_idx == len(path_segments)

        part = pattern_parts[p_idx]
        
        if part[0] == 'glob_seg':
            # '**' matches zero or more segments
            # Try matching 0 segments, 1 segment, etc.
            for k in range(s_idx, len(path_segments) + 1):
                if solve(p_idx + 1, k, pattern_parts, path_segments):
                    return True
            return False

        if part[0] == 'sep':
            if s_idx < len(path_segments):
                # Check if we can skip the separator if it's an empty segment match
                # But in this logic, '/' is a structural delimiter.
                # To handle 'a/**/b' vs 'a/b', we treat segments as the units.
                pass 
            # If it's the last separator in a pattern, it's tricky. 
            # But our segments are split by '/'.
            return False

        # Handle segments
        # If we are at the start of a segment or after a separator
        # This is a recursive backtracking matcher.
        
        # To handle the structure, we must ensure we don't match '/' inside a segment.
        # The easiest way is to split path into segments first.
        return False # Placeholder

    # Redefining approach: Split pattern and path into segments.
    # A segment is a sequence of atoms (lit, ?, *, [], etc.) separated by '/'
    
    def get_segments(p_str):
        segments = []
        i = 0
        while i < len(p_str):
            if p_str[i] == '\\':
                char = p_str[i+1] if i+1 < len(p_str) else '\\'
                segments.append(('lit', char))
                i += 2
            elif p_str[i] == '[':
                # Simplified class parser for the segment logic
                i += 1
                negate = False
                if i < len(p_str) and p_str[i] == '!':
                    negate = True
                    i += 1
                chars = set()
                ranges = []
                while i < len(p_s) and p_str[i] != ']':
                    if i + 2 < len(p_s) and p_str[i+1] == '-':
                        ranges.append((p_str[i], p_str[i+2]))
                        i += 3
                    else:
                        chars.add(p_str[i])
                        i += 1
                if i < len(p_str): i += 1
                def check(c, chars=chars, ranges=ranges, negate=negate):
                    found = any(r[0] <= c <= r[1] for r in ranges) or (c in chars)
                    return not found if negate else found
                segments.append(('class', check))
            elif p_str[i] == '*':
                if i + 1 < len(p_str) and p_str[i+1] == '*':
                    segments.append(('glob_seg', True))
                    i += 2
                else:
                    segments.append(('glob_char', False))
                    i += 1
            elif p_str[i] == '?':
                segments.append(('glob_char', True))
                i += 1
            elif p_str[i] == '/':
                segments.append(('sep', '/'))
                i += 1
            else:
                segments.append(('lit', p_str[i]))
                i += 1
        return segments

    # Let's use a more robust approach: 
    # 1. Parse pattern into a list of segments. Each segment is a list of atoms.
    # 2. Split path by '/'.
    
    def parse_to_atoms(p):
        atoms = []
        i = 0
        while i < len(p):
            if p[i] == '\\':
                if i + 1 < len(p):
                    atoms.append(('lit', p[i+1]))
                    i += 2
                else:
                    atoms.append(('lit', '\\'))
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
                        chars.add( de_char := p[i])
                        i += 1
                if i < len(p): i += 1
                def make_check(c_set, r_list, n):
                    match_found = any(r[0] <= c <= r[1] for r in r_list) or (c in c_set)
                    return not match_found if n else match_found
                # We must capture current scope variables
                def check(c, cs=chars, rs=ranges, n=negate):
                    return make_check(cs, rs, n)(c) if False else (any(r[0] <= c <= r[1] for r in ranges) or (c in chars)) if not negate else (not (any(r[0] <= c <= r[1] for r in ranges) or (c in chars)))
                
                # To avoid closure issues in recursion, we'll use a lambda-like structure
                atoms.append(('class', (chars, ranges, negate)))
            elif p[i] == '*':
                if i + 1 < len(p) and p[i+1] == '*':
                    atoms.append(('glob_seg', True))
                    i += 2
                else:
                    atoms.append(('glob_char', False))
                    i += 1
            elif p[i] == '?':
                atoms.append(('glob_char', True))
                i += 1
            elif p[i] == '/':
                atoms.append(('sep', '/'))
                i += 1
            else:
                atoms.append(('lit', p[i]))
                i += 1
        return atoms

    # Re-thinking: The structure is: Pattern -> Segments (separated by /)
    # A Segment can contain '**' or atoms.
    
    def get_pattern_structure(p):
        # Returns a list of segments. A segment is a list of atoms.
        # Atoms: ('lit', char), ('class', (chars, ranges, negate)), ('glob_char', bool), ('glob_seg', True)
        # A 'sep' is a delimiter.
        parts = []
        i = 0
        while i < len(p):
            segment = []
            while i < len(p) and p[i] != '/':
                if p[i] == '\\':
                    if i + 1 < len(p):
                        segment.append(('lit', p[i+1]))
                        i += 2
                    else:
                        segment.append(('lit', '\\'))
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
                    segment.append(('class', (chars, ranges, negate)))
                elif p[i] == '*':
                    if i + 1 < len(p) and p[i+1] == '*':
                        segment.append(('glob_seg', True))
                        i += 2
                    else:
                        segment.append(('glob_char', False))
                        i += 1
                elif p[i] == '?':
                    segment.append(('glob_char', True))
                    i += 1
                else:
                    segment.append(('lit', p[i]))
                    i += 1
            parts.append(segment)
            if i < len(p) and p[i] == '/':
                i += 1
                if i == len(p): # trailing slash
                    parts.append([])
        return parts

    def check_class(c, data):
        chars, ranges, negate = data
        found = any(r[0] <= c <= r[1] for r in ranges) or (c in chars)
        return not found if negate else found

    def match_segment(atoms, seg_text):
        # atoms: list of atoms, seg_text: the string segment
        memo = {}
        def solve_seg(a_idx, s_idx):
            state = (a_idx, s_idx)
            if state in memo: return memo[state]
            
            if a_idx == len(atoms):
                return s_idx == len(seg_text)
            
            atom = atoms[a_idx]
            if atom[0] == 'glob_seg':
                # '**' in a segment: matches zero or more characters.
                # Since it's in a segment, it's essentially '.*'
                for k in range(s_idx, len(seg_text) + 1):
                    if solve_seg(a_idx + 1, k):
                        memo[state] = True
                        return True
                memo[state] = False
                return False
            
            if atom[0] == 'lit':
                if s_idx < len(seg_text) and atom[1] == seg_text[s_idx]:
                    res = solve_seg(a_idx + 1, s_idx + 1)
                    memo[state] = res
                    return res
                memo[state] = False
                return False
            elif atom[0] == 'glob_char':
                if s_idx < len(seg_text):
                    res = solve_seg(a_idx + 1, s_idx + 1)
                    memo[state] = res
                    return res
                memo[state] = False
                return False
            elif atom[0] == 'class':
                if s_idx < len(seg_text) and check_class(seg_text[s_idx], atom[1]):
                    res = solve_seg(a_idx + 1, s_idx + 1)
                    memo[state] = res
                    return res
                memo[state] = False
                return False
            return False

        return solve_seg(0, 0)

    # The above segment matcher is slightly wrong because '**' can match across segments.
    # Let's use a simpler approach.
    # 1. Generate a list of atoms for the whole pattern where '/' is a special separator.
    # 2. Split path into segments.
    
    # Re-read: 'a/**/b' matches 'a/b' as well as 'a/x/y/b'.
    # This means '**' is a segment-level wildcard.

    def build_atoms(p):
        atoms = []
        i = 0
        while i < len(p):
            if p[i] == '\\':
                atoms.append(('lit', p[i+1] if i+1 < len(p) else '\\'))
                i += 2
            elif p[i] == '[':
                i += 1
                negate = False
                if i < len(p) and p[i] == '!':
                    negate = True
                    i += 1
                chars, ranges = set(), []
                while i < len(p) and p[i] != ']':
                    if i + 2 < len(p) and p[i+1] == '-':
                        ranges.append((p[i], p[i+2]))
                        i += 3
                    else:
                        chars.add(p[i]); i += 1
                if i < len(p): i += 1
                atoms.append(('class', (chars, ranges, negate)))
            elif p[i] == '*':
                if i + 1 < len(p) and p[i+1] == '*':
                    atoms.append(('glob_seg', True))
                    i += 2
                else:
                    atoms.append(('glob_char', False))
                    i += 1
            elif p[i] == '?':
                atoms.append(('glob_char', True))
                i += 1
            elif p[i] == '/':
                atoms.append(('sep', '/'))
                i += 1
            else:
                atoms.append(('lit', p[i]))
                i += 1
        return atoms

    def solve_recursive(atoms, segments, a_idx, s_idx):
        # a_idx: index in atoms
        # s_idx: index in segments
        # segments: list of strings (split by /)
        
        if a_idx == len(atoms):
            return s_idx == len(segments)

        atom = atoms[a_idx]

        if atom[0] == 'glob_seg':
            # '**' matches zero or more segments
            for k in range(s_idx, len(segments) + 1):
                if solve_recursive(atoms, segments, a_idx + 1, k):
                    return True
            return False
        
        if atom[0] == 'sep':
            # If the next atom is not a glob_seg, we must consume exactly one segment if possible
            # But 'a/' matches 'a/'. In our segments, 'a/' -> ['a', '']
            # The separator in the pattern should match the '/' in the path.
            # If we are at a separator, we must ensure we are at the end of the current segment.
            
            # To handle 'a/b' where segments are ['a', 'b']
            # We need to know if we just finished a segment.
            # Let's refine: atoms are the pattern, segments are the path.
            
            # If we are at a separator, we are moving from one segment to the next.
            # This only happens if the current segment is empty or we just finished a segment.
            # This is getting complex. Let's simplify.
            return False

    # Final attempt at logic:
    # 1. Split pattern into "blocks" separated by '/'. Each block is a list of atoms.
    # 2. Split path into "segments" separated by '/'.
    # 3. Use recursion: match_blocks(block_idx, segment_idx)
    
    def get_blocks(p):
        blocks = []
        current_block = []
        i = 0
        while i < len(p):
            if p[i] == '\\':
                current_block.append(('lit', p[i+