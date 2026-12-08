def match(pattern, path):
    def match_segment(p_seg, seg):
        # p_seg is a pattern segment (not '**'), seg is a path segment
        pi = 0
        si = 0
        while si < len(seg) or pi < len(p_seg):
            if pi < len(p_seg) and p_seg[pi] == '\\':
                if pi + 1 < len(p_seg):
                    pi += 1
                    if si >= len(seg) or seg[si] != p_seg[pi]:
                        return False
                    pi += 1
                    si += 1
                else:
                    # Trailing backslash, treat as literal backslash
                    if si >= len(seg) or seg[si] != '\\':
                        return False
                    pi += 1
                    si += 1
            elif pi < len(p_seg) and p_seg[pi] == '?':
                if si >= len(seg) or seg[si] == '/':
                    return False
                pi += 1
                si += 1
            elif pi < len(p_seg) and p_seg[pi] == '[':
                # Character class
                if si >= len(seg) or seg[si] == '/':
                    return False
                pi += 1
                negated = False
                if pi < len(p_seg) and p_seg[pi] == '!':
                    negated = True
                    pi += 1
                # Find closing bracket
                bracket_end = pi
                if bracket_end < len(p_seg) and p_seg[bracket_end] == ']':
                    # Empty class, not allowed
                    return False
                # Handle ']' as first char in class
                if bracket_end < len(p_seg) and p_seg[bracket_end] == ']':
                    bracket_end += 1
                # Find the closing bracket
                while bracket_end < len(p_seg) and p_seg[bracket_end] != ']':
                    if p_seg[bracket_end] == '\\' and bracket_end + 1 < len(p_seg):
                        bracket_end += 2
                    else:
                        bracket_end += 1
                if bracket_end >= len(p_seg):
                    return False
                # Parse the class content
                class_content = p_seg[pi:bracket_end]
                pi = bracket_end + 1
                char = seg[si]
                matched = False
                i = 0
                while i < len(class_content):
                    if i + 2 < len(class_content) and class_content[i+1] == '-':
                        # Range
                        start = class_content[i]
                        end = class_content[i+2]
                        # Handle escapes in range
                        if start == '\\' and i + 1 < len(class_content):
                            start = class_content[i+1]
                        if end == '\\' and i + 3 < len(class_content):
                            end = class_content[i+3]
                        if ord(start) <= ord(char) <= ord(end):
                            matched = True
                            break
                        i += 3
                    else:
                        # Single char
                        c = class_content[i]
                        if c == '\\' and i + 1 < len(class_content):
                            c = class_content[i+1]
                        if c == char:
                            matched = True
                            break
                        i += 1
                if negated:
                    matched = not matched
                if not matched:
                    return False
                si += 1
            elif pi < len(p_seg) and p_seg[pi] == '*':
                # '*' in segment matches any chars except '/'
                # Try matching 0, 1, 2, ... chars
                if pi + 1 == len(p_seg):
                    # '*' at end of segment, match rest of segment
                    return seg.find('/') == -1
                # Try all possible lengths
                for k in range(len(seg) + 1):
                    if k > 0 and seg[k-1] == '/':
                        break
                    if match_segment(p_seg[pi+1:], seg[k:]):
                        return True
                return False
            else:
                # Literal char
                if pi >= len(p_seg) or si >= len(seg) or p_seg[pi] != seg[si]:
                    return False
                pi += 1
                si += 1
        return True

    # Split pattern and path into segments
    p_segments = pattern.split('/')
    s_segments = path.split('/')
    
    # Handle '**' in pattern
    def match_recursive(pi, si):
        # pi: index in p_segments, si: index in s_segments
        if pi == len(p_segments):
            return si == len(s_segments)
        
        if p_segments[pi] == '**':
            # '**' matches zero or more segments
            # Try matching 0 segments
            if match_recursive(pi + 1, si):
                return True
            # Try matching 1 or more segments
            for k in range(si, len(s_segments)):
                # Try matching s_segments[si:k+1] with p_segments[pi-1] if pi > 0
                if pi > 0 and not match_segment(p_segments[pi-1], '/'.join(s_segments[si:k+1])):
                    continue
                # Try matching current segment with p_segments[pi] (which is '**')
                # Actually, we need to match the segment at si with p_segments[pi-1] if pi > 0
                # But since '**' can match zero segments, we already tried that
                # For matching one or more segments, we need to check if the segment at k+1 matches p_segments[pi+1]
                # But we can also have multiple segments matched by '**'
                # So try matching from si to k+1 with p_segments[pi] (but '**' doesn't consume a segment directly)
                # Actually, '**' matches whole segments, so we try matching p_segments[pi+1] against s_segments[k+1:]
                if match_recursive(pi, k + 1):
                    return True
            return False
        else:
            # Regular segment
            if si >= len(s_segments):
                return False
            if not match_segment(p_segments[pi], s_segments[si]):
                return False
            return match_recursive(pi + 1, si + 1)
    
    return match_recursive(0, 0)