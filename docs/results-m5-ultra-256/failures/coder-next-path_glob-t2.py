def match(pattern, path):
    def match_here(p_idx, path_idx):
        # Base cases
        if p_idx == len(pattern) and path_idx == len(path):
            return True
        if p_idx == len(pattern):
            return False
        if path_idx == len(path):
            # Check if remaining pattern can match empty string
            while p_idx < len(pattern):
                if pattern[p_idx] == '*' and (p_idx + 1 >= len(pattern) or pattern[p_idx+1] != '*'):
                    p_idx += 1
                elif pattern[p_idx:p_idx+2] == '**':
                    p_idx += 2
                else:
                    return False
            return True
        
        # Check for '**' (double star)
        if pattern[p_idx:p_idx+2] == '**':
            # '**' matches zero or more whole segments
            # First try matching zero segments
            if match_here(p_idx + 2, path_idx):
                return True
            # Try matching one or more segments (consume until next slash)
            while path_idx < len(path) and path[path_idx] != '/':
                path_idx += 1
            # If we've consumed the whole path, check if rest of pattern matches empty
            if path_idx == len(path):
                # Skip any trailing '**'
                temp_p_idx = p_idx + 2
                while temp_p_idx < len(pattern) and pattern[temp_p_idx-1] == '/':
                    temp_p_idx += 1
                if temp_p_idx == len(pattern) or (temp_p_idx == len(pattern) - 2 and pattern[temp_p_idx:temp_p_idx+2] == '**'):
                    return True
                else:
                    return False
            # Move past the slash and try again
            if path_idx < len(path) and path[path_idx] == '/':
                path_idx += 1
                return match_here(p_idx, path_idx)
        
        # Handle single path segment (between slashes)
        # Extract next segment from path
        path_start = path_idx
        while path_idx < len(path) and path[path_idx] != '/':
            path_idx += 1
        segment = path[path_start:path_idx]
        
        # If we're at the end of path and have no more pattern segments, check if pattern is empty
        if path_idx == len(path) and path_idx == path_start:
            # Empty path segment
            # Pattern must have only '*' or '**' left
            temp_p_idx = p_idx
            while temp_p_idx < len(pattern):
                if pattern[temp_p_idx] == '*' and (temp_p_idx + 1 >= len(pattern) or pattern[temp_p_idx+1] != '*'):
                    temp_p_idx += 1
                elif pattern[temp_p_idx-1] == '/' and pattern[temp_p_idx] == '*':
                    temp_p_idx += 1
                else:
                    break
            return temp_p_idx == len(pattern)
        
        # Process pattern for this segment
        pat_start = p_idx
        while p_idx < len(pattern) and pattern[p_idx] != '/':
            p_idx += 1
        seg_pattern = pattern[pat_start:p_idx]
        
        # Check if segment pattern matches the segment
        if not match_segment(seg_pattern, segment):
            # If we have '**' in pattern (not at start), try to skip segments
            # But since we're in a segment, check if we can skip to next '**'
            temp_p_idx = pat_start
            while temp_p_idx < len(pattern):
                if pattern[temp_p_idx] == '/':
                    temp_p_idx += 1
                    if temp_p_idx < len(pattern) and pattern[temp_p_idx:temp_p_idx+2] == '**':
                        # Skip this segment and try matching from '**'
                        if match_here(temp_p_idx + 2, path_start):
                            return True
                temp_p_idx += 1
            return False
        
        # Continue matching after this segment
        if path_idx < len(path):
            # Skip the slash
            path_idx += 1
        return match_here(p_idx, path_idx)
    
    def match_segment(pattern, segment):
        p_idx = 0
        s_idx = 0
        
        while p_idx < len(pattern):
            if p_idx + 1 < len(pattern) and pattern[p_idx] == '\\':
                # Escaped character
                p_idx += 1
                if s_idx >= len(segment) or pattern[p_idx] != segment[s_idx]:
                    return False
                p_idx += 1
                s_idx += 1
            elif pattern[p_idx] == '?':
                if s_idx >= len(segment):
                    return False
                if segment[s_idx] == '/':
                    return False
                p_idx += 1
                s_idx += 1
            elif pattern[p_idx] == '*':
                # '*' matches zero or more non-slash characters
                # Try matching zero characters first
                if match_segment(pattern[p_idx+1:], segment[s_idx:]):
                    return True
                # Try matching one or more characters
                if s_idx >= len(segment) or segment[s_idx] == '/':
                    return False
                # Try increasing length
                for i in range(s_idx, len(segment)):
                    if segment[i] == '/':
                        break
                    if match_segment(pattern[p_idx+1:], segment[i+1:]):
                        return True
                return False
            elif pattern[p_idx] == '[':
                # Character class
                if s_idx >= len(segment) or segment[s_idx] == '/':
                    return False
                char = segment[s_idx]
                p_idx += 1
                negated = False
                if p_idx < len(pattern) and pattern[p_idx] == '!':
                    negated = True
                    p_idx += 1
                matched = False
                # Handle ']' as first char in class
                if p_idx < len(pattern) and pattern[p_idx] == ']':
                    matched = (char == ']')
                    p_idx += 1
                # Parse the class
                while p_idx < len(pattern) and pattern[p_idx] != ']':
                    if p_idx + 2 < len(pattern) and pattern[p_idx+1] == '-' and pattern[p_idx+2] != ']':
                        # Range
                        start = pattern[p_idx]
                        end = pattern[p_idx+2]
                        if start <= char <= end:
                            matched = True
                        p_idx += 3
                    else:
                        # Single char
                        if pattern[p_idx] == char:
                            matched = True
                        p_idx += 1
                # Skip closing bracket
                if p_idx < len(pattern) and pattern[p_idx] == ']':
                    p_idx += 1
                else:
                    # No closing bracket, treat as literal '['
                    return False
                
                if negated:
                    matched = not matched
                
                if not matched:
                    return False
                s_idx += 1
            else:
                # Literal character
                if s_idx >= len(segment) or pattern[p_idx] != segment[s_idx]:
                    return False
                p_idx += 1
                s_idx += 1
        
        return s_idx == len(segment)
    
    # Handle edge cases with empty path
    if path == "":
        # Pattern must be empty or consist only of '*'/'**'
        i = 0
        while i < len(pattern):
            if pattern[i] == '*':
                if i + 1 < len(pattern) and pattern[i+1] == '*':
                    i += 2
                else:
                    i += 1
            elif pattern[i] == '/':
                i += 1
            else:
                return False
        return True
    
    return match_here(0, 0)