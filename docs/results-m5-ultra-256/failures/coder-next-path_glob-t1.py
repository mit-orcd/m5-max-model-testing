def match(pattern, path):
    def match_segment(pat, seg):
        i, j = 0, 0
        while i < len(pat) or j < len(seg):
            if i < len(pat):
                c = pat[i]
                if c == '\\':
                    if i + 1 < len(pat):
                        i += 1
                        if j >= len(seg) or pat[i] != seg[j]:
                            return False
                        i += 1
                        j += 1
                        continue
                    else:
                        # Trailing backslash - escape nothing
                        return False
                elif c == '?':
                    if j >= len(seg) or seg[j] == '/':
                        return False
                    i += 1
                    j += 1
                elif c == '*':
                    # '*' matches any chars except '/'
                    if i + 1 < len(pat) and pat[i + 1] == '*':
                        # This is '**', handled separately
                        return False
                    # Try matching zero or more non-slash chars
                    while j <= len(seg):
                        if match_segment(pat[i + 1:], seg[j:]):
                            return True
                        if j < len(seg) and seg[j] == '/':
                            return False
                        j += 1
                    return False
                elif c == '[':
                    # Character class
                    if j >= len(seg) or seg[j] == '/':
                        return False
                    end = i + 1
                    negated = False
                    if end < len(pat) and pat[end] == '!':
                        negated = True
                        end += 1
                    if end < len(pat) and pat[end] == ']':
                        end += 1
                    # Find closing bracket
                    while end < len(pat) and pat[end] != ']':
                        if pat[end] == '\\':
                            end += 2
                        else:
                            end += 1
                    if end >= len(pat):
                        return False
                    # Parse character class
                    match_char = seg[j]
                    matched = False
                    k = i + 1
                    if k < end:
                        if pat[k] == '!':
                            k += 1
                        while k < end:
                            if pat[k] == '\\':
                                k += 1
                                if k < end:
                                    if pat[k] == match_char:
                                        matched = True
                                        break
                                    k += 1
                                else:
                                    break
                            elif k + 2 < end and pat[k + 1] == '-':
                                # Range
                                start_char = pat[k]
                                end_char = pat[k + 2]
                                if start_char <= match_char <= end_char:
                                    matched = True
                                    break
                                k += 3
                            else:
                                if pat[k] == match_char:
                                    matched = True
                                    break
                                k += 1
                    if negated:
                        matched = not matched
                    if not matched:
                        return False
                    i = end + 1
                    j += 1
                else:
                    if j >= len(seg) or c != seg[j]:
                        return False
                    i += 1
                    j += 1
            else:
                return False
        return True

    def match_path(pat_list, seg_list):
        i, j = 0, 0
        
        while i < len(pat_list) or j < len(seg_list):
            if i < len(pat_list):
                pat_seg = pat_list[i]
                if pat_seg == '**':
                    if i + 1 == len(pat_list):
                        # '**' at end matches all remaining segments
                        return True
                    # Try matching zero or more segments
                    for k in range(j, len(seg_list) + 1):
                        if match_path(pat_list[i + 1:], seg_list[k:]):
                            return True
                    return False
                else:
                    if j >= len(seg_list):
                        return False
                    if not match_segment(pat_seg, seg_list[j]):
                        return False
                    i += 1
                    j += 1
            else:
                return False
        return True
    
    # Handle escaping in the pattern to split segments properly
    i = 0
    segments = []
    current = []
    while i < len(pattern):
        c = pattern[i]
        if c == '\\' and i + 1 < len(pattern):
            current.append(pattern[i + 1])
            i += 2
        elif c == '/':
            segments.append(''.join(current))
            current = []
            i += 1
        else:
            current.append(c)
            i += 1
    segments.append(''.join(current))
    
    # Split path into segments
    path_segs = path.split('/') if path else []
    
    return match_path(segments, path_segs)