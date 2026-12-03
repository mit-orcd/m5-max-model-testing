def match(pattern, path):
    def match_segment(p_seg, seg):
        # Handle backslash escapes
        i = 0
        p_len = len(p_seg)
        s_len = len(seg)
        while i < p_len:
            c = p_seg[i]
            if c == '\\':
                i += 1
                if i >= p_len:
                    return False
                if p_seg[i] != seg[i-1] if i-1 < s_len else False:
                    return False
                i += 1
                continue
            elif c == '?':
                if i >= s_len or seg[i] == '/':
                    return False
                i += 1
                continue
            elif c == '*':
                # '*' matches zero or more non-slash characters
                # Try matching 0, 1, 2, ... characters
                j = i + 1
                # Skip consecutive '*'s
                while j < p_len and p_seg[j] == '*':
                    j += 1
                # Try all possible lengths
                for k in range(s_len - i + 1):
                    if match_segment(p_seg[j:], seg[i+k:]):
                        return True
                return False
            elif c == '[':
                # Character class
                j = i + 1
                neg = False
                if j < p_len and p_seg[j] == '!':
                    neg = True
                    j += 1
                # Find closing bracket
                bracket_end = j
                while bracket_end < p_len and p_seg[bracket_end] != ']':
                    bracket_end += 1
                if bracket_end >= p_len:
                    return False
                # Extract class content
                class_content = p_seg[j:bracket_end]
                # Check if current character matches
                if i >= s_len or seg[i] == '/':
                    return False
                char = seg[i]
                matched = False
                k = 0
                while k < len(class_content):
                    if k + 2 < len(class_content) and class_content[k+1] == '-' and class_content[k+2] != ']':
                        # Range
                        start = class_content[k]
                        end = class_content[k+2]
                        if start <= char <= end:
                            matched = True
                            break
                        k += 3
                    else:
                        if class_content[k] == char:
                            matched = True
                            break
                        k += 1
                if neg:
                    matched = not matched
                if not matched:
                    return False
                i += 1
                i = bracket_end + 1
                continue
            else:
                # Literal character
                if i >= s_len or p_seg[i] != seg[i]:
                    return False
                i += 1
        return i == s_len
    
    # Split pattern and path by '/'
    p_parts = pattern.split('/')
    parts = path.split('/')
    
    # Handle '**' patterns
    def match_recursive(p_idx, seg_idx):
        # Base cases
        if p_idx == len(p_parts):
            return seg_idx == len(parts)
        if seg_idx == len(parts):
            # Check if remaining pattern parts are all empty or '**'
            for i in range(p_idx, len(p_parts)):
                if p_parts[i] != '**':
                    return False
            return True
        
        p_part = p_parts[p_idx]
        
        # Handle '**'
        if p_part == '**':
            # Try matching 0 segments
            if match_recursive(p_idx + 1, seg_idx):
                return True
            # Try matching 1 or more segments
            for k in range(seg_idx, len(parts)):
                if match_recursive(p_idx + 1, k + 1):
                    return True
            return False
        
        # Regular segment matching
        if not match_segment(p_part, parts[seg_idx]):
            return False
        
        return match_recursive(p_idx + 1, seg_idx + 1)
    
    return match_recursive(0, 0)