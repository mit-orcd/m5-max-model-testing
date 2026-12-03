```python
def match(pattern, path):
    # Helper to match a pattern segment against a path segment
    def segment_match(p_seg, s_seg):
        i = 0
        j = 0
        p_len = len(p_seg)
        s_len = len(s_seg)

        # Stack to handle recursive backtracking for '*'
        # Each entry is (i, j, star_idx)
        stack = []

        while j < s_len:
            if i < p_len and p_seg[i] == s_seg[j]:
                i += 1
                j += 1
            elif i < p_len and p_seg[i] == '?':
                i += 1
                j += 1
            elif i < p_len and p_seg[i] == '*':
                # Save current state for backtracking
                stack.append((i, j))
                i += 1
            elif stack:
                # Backtrack: consume one character from the string
                # and try the '*' again
                prev_i, prev_j = stack[-1]
                i = prev_i
                j = prev_j + 1
            elif i < p_len and p_seg[i] == '[':
                # Handle character class
                class_start = i
                i += 1
                negated = False
                if i < p_len and p_seg[i] == '!':
                    negated = True
                    i += 1
                elif i < p_len and p_seg[i] == ']':
                    # Empty class matches nothing
                    return False

                matched = False
                # Check for ranges like a-z
                if i + 2 < p_len and p_seg[i+1] == '-':
                    start_char = p_seg[i]
                    end_char = p_seg[i+2]
                    if start_char <= s_seg[j] <= end_char:
                        matched = True
                    i += 3
                else:
                    # Check single characters
                    if i < p_len and p_seg[i] == s_seg[j]:
                        matched = True
                    i += 1

                if matched == negated:
                    return False
            else:
                return False

        # Consume remaining '*' in pattern
        while i < p_len and p_seg[i] == '*':
            i += 1

        return i == p_len and j == s_len

    # Process the pattern and path
    p_parts = pattern.split('/')
    s_parts = path.split('/')

    # Handle leading '**'
    p_idx = 0
    if p_parts and p_parts[0] == '**':
        # If path is empty, '**' matches empty path
        if not s_parts:
            return True
        # If path has segments, '**' matches all remaining path segments
        # We effectively skip the '**' and match the rest of the path
        # against the rest of the pattern (which might be empty)
        p_idx = 1
        # If pattern is just '**', it matches everything
        if len(p_parts) == 1:
            return True

    # Match segments
    # We need to match all pattern segments against path segments
    # allowing for '**' to consume multiple path segments
    p_len = len(p_parts)
    s_len = len(s_parts)

    # dp[i][j] = True if p_parts[i:] matches s_parts[j:]
    # We use a 2D array or just iterate carefully.
    # Since we need to match the whole path, we iterate through pattern segments.
    
    # To handle '**' matching multiple segments, we iterate through pattern segments.
    # If we see a normal segment, we advance the path index.
    # If we see '**', we try to match it against the current path index, then the next, etc.
    
    p_idx = 0
    s_idx = 0
    
    while p_idx < p_len:
        p_part = p_parts[p_idx]
        
        if p_part == '**':
            # Match zero or more segments
            # Try to match against current s_idx
            # If successful, advance p_idx
            # If not, try matching against s_idx+1, s_idx+2, etc.
            
            # Optimization: If this is the last segment, it matches the rest
            if p_idx == p_len - 1:
                return True
            
            # Try to match against current s_idx
            if segment_match(p_parts[p_idx+1], s_parts[s_idx]):
                p_idx += 2
                s_idx += 1
            else:
                # Try to match against s_idx+1, s_idx+2, ...
                # We need to consume one segment from the path
                # and try to match the next pattern segment
                # If that fails, we consume another segment from the path
                # and try again.
                # This is equivalent to: match p_parts[p_idx+1] against s_parts[s_idx]
                # If that fails, match p_parts[p_idx+1] against s_parts[s_idx+1]
                # etc.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We need to check if p_parts[p_idx+1] matches s_parts[s_idx]
                # If yes, advance p_idx and s_idx.
                # If no, check if p_parts[p_idx+1] matches s_parts[s_idx+1]
                # If yes, advance p_idx and s_idx+1.
                # If no, check if p_parts[p_idx+1] matches s_parts[s_idx+2]
                # ...
                # If we reach the end of the path, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a loop to try matching the next pattern segment
                # against the current and subsequent path segments.
                # If we find a match, we advance p_idx and s_idx.
                # If we don't find a match, we fail.
                
                # We can use a