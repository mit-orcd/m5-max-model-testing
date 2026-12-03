def match(pattern, path):
    """
    Returns True if a glob pattern matches a whole path.
    Paths are separated by '/'.
    '?' matches exactly one character but never '/'.
    '*' matches zero or more characters but never '/'.
    A path segment that is exactly '**' matches zero or more whole segments.
    Square brackets are a character class matching one character.
    A backslash escapes the next character so it is treated literally.
    The whole path must match, not a prefix.
    """
    # Tokenize the pattern into segments
    # We need to handle '**' as a special segment
    
    # First, let's parse the pattern into a list of segments
    # Each segment is either '**' or a list of pattern characters
    
    def parse_pattern(pattern):
        """Parse pattern into segments. Each segment is a list of tokens."""
        segments = []
        current_segment = []
        i = 0
        n = len(pattern)
        
        while i < n:
            if pattern[i] == '/':
                segments.append(current_segment)
                current_segment = []
                i += 1
            else:
                if pattern[i] == '\\' and i + 1 < n:
                    # Escaped character
                    current_segment.append(('literal', pattern[i + 1]))
                    i += 2
                elif pattern[i] == '?':
                    current_segment.append(('question', None))
                    i += 1
                elif pattern[i] == '*':
                    current_segment.append(('star', None))
                    i += 1
                elif pattern[i] == '[':
                    # Parse character class
                    j = i + 1
                    negate = False
                    if j < n and pattern[j] == '!':
                        negate = True
                        j += 1
                    chars = []
                    while j < n and pattern[j] != ']':
                        if pattern[j] == '\\' and j + 1 < n:
                            chars.append(pattern[j + 1])
                            j += 2
                        elif j + 2 < n and pattern[j + 1] == '-':
                            # Range
                            start = pattern[j]
                            end = pattern[j + 2]
                            for c in range(ord(start), ord(end) + 1):
                                chars.append(chr(c))
                            j += 3
                        else:
                            chars.append(pattern[j])
                            j += 1
                    if j < n and pattern[j] == ']':
                        j += 1
                    current_segment.append(('class', (negate, chars)))
                    i = j
                else:
                    current_segment.append(('literal', pattern[i]))
                    i += 1
        
        segments.append(current_segment)
        return segments
    
    def parse_path(path):
        """Parse path into segments."""
        if path == '':
            return []
        return path.split('/')
    
    pattern_segments = parse_pattern(pattern)
    path_segments = parse_path(path)
    
    # Now we need to match pattern_segments against path_segments
    # Use dynamic programming or recursion with memoization
    
    # dp[i][j] = True if pattern_segments[i:] matches path_segments[j:]
    m = len(pattern_segments)
    n = len(path_segments)
    
    # Use memoization
    memo = {}
    
    def match_segment(pattern_seg, path_seg):
        """Check if a single pattern segment matches a single path segment."""
        if len(pattern_seg) != len(path_seg):
            return False
        for ptok, pchar in zip(pattern_seg, path_seg):
            if ptok[0] == 'literal':
                if ptok[1] != pchar:
                    return False
            elif ptok[0] == 'question':
                if pchar == '/':
                    return False
            elif ptok[0] == 'star':
                # Star matches zero or more characters, but we're matching character by character
                # This shouldn't happen in segment matching since star is within a segment
                # Actually, star matches within a segment, so we need to handle it differently
                # Let me reconsider the approach
                pass
            elif ptok[0] == 'class':
                negate, chars = ptok[1]
                if pchar == '/':
                    return False
                if negate:
                    if pchar in chars:
                        return False
                else:
                    if pchar not in chars:
                        return False
        return True
    
    # The above approach is flawed because '*' can match multiple characters within a segment.
    # Let me use a different approach: convert the pattern to a regex-like structure and use DP.
    
    # Better approach: Use DP where we process the pattern and path character by character,
    # but handle '/' specially.
    
    # Let me restart with a cleaner approach using DP on the full strings.
    
    def match_full(pattern, path):
        """Match pattern against path using DP."""
        m = len(pattern)
        n = len(path)
        
        # dp[i][j] = True if pattern[i:] matches path[j:]
        # Use memoization to avoid recomputation
        
        memo = {}
        
        def dp(i, j):
            if (i, j) in memo:
                return memo[(i, j)]
            
            if i == m:
                result = (j == n)
                memo[(i, j)] = result
                return result
            
            if j == n:
                # Only remaining pattern can match if it's all stars or ** segments
                # Check if remaining pattern can match empty
                result = can_match_empty(pattern, i)
                memo[(i, j)] = result
                return result
            
            c = pattern[i]
            
            if c == '\\' and i + 1 < m:
                # Escaped character
                if path[j] == pattern[i + 1]:
                    result = dp(i + 2, j + 1)
                else:
                    result = False
                memo[(i, j)] = result
                return result
            
            if c == '?':
                if path[j] != '/':
                    result = dp(i + 1, j + 1)
                else:
                    result = False
                memo[(i, j)] = result
                return result
            
            if c == '*':
                # Check if this is part of a '**' segment
                # We need to determine if this '*' is in a segment that is exactly '**'
                # Let's check: is the current segment exactly '**'?
                
                # Find the start of the current segment
                seg_start = i
                while seg_start > 0 and pattern[seg_start - 1] != '/':
                    seg_start -= 1
                
                # Find the end of the current segment
                seg_end = i
                while seg_end < m and pattern[seg_end] != '/':
                    seg_end += 1
                
                seg = pattern[seg_start:seg_end]
                
                if seg == '**':
                    # '**' matches zero or more whole segments
                    # Option 1: match zero segments (skip the '**' segment)
                    # We need to skip to the next segment
                    next_i = seg_end
                    if next_i < m and pattern[next_i] == '/':
                        next_i += 1  # skip the '/'
                    
                    # Option 2: match one or more segments
                    # Try to match the next segment of the path
                    # Find the end of the current path segment
                    path_seg_end = j
                    while path_seg_end < n and path[path_seg_end] != '/':
                        path_seg_end += 1
                    
                    # Option 1: skip '**' (match zero segments)
                    result1 = dp(next_i, j)
                    
                    # Option 2: match at least one segment
                    # The current path segment must be fully consumed
                    # Then continue matching from the next path segment
                    if path_seg_end < n:
                        # There's a '/' after the current path segment
                        result2 = dp(next_i, path_seg_end + 1)
                    else:
                        # Current path segment goes to the end
                        result2 = dp(next_i, path_seg_end)
                    
                    result = result1 or result2
                    memo[(i, j)] = result
                    return result
                else:
                    # Regular '*' within a segment
                    # Matches zero or more characters (not '/')
                    # Option 1: match zero characters
                    result1 = dp(i + 1, j)
                    
                    # Option 2: match one or more characters
                    if path[j] != '/':
                        result2 = dp(i, j + 1)
                    else:
                        result2 = False
                    
                    result = result1 or result2
                    memo[(i, j)] = result
                    return result
            
            if c == '[':
                # Parse character class
                j2 = i + 1
                negate = False
                if j2 < m and pattern[j2] == '!':
                    negate = True
                    j2 += 1
                chars = set()
                while j2 < m and pattern[j2] != ']':
                    if pattern[j2] == '\\' and j2 + 1 < m:
                        chars.add(pattern[j2 + 1])
                        j2 += 2
                    elif j2 + 2 < m and pattern[j2 + 1] == '-':
                        start = pattern[j2]
                        end = pattern[j2 + 2]
                        for ch in range(ord(start), ord(end) + 1):
                            chars.add(chr(ch))
                        j2 += 3
                    else:
                        chars.add(pattern[j2])
                        j2 += 1
                if j2 < m and pattern[j2] == ']':
                    j2 += 1
                
                if path[j] == '/':
                    result = False
                else:
                    if negate:
                        if path[j] in chars:
                            result = False
                        else:
                            result = dp(i + (j2 - i), j + 1)
                    else:
                        if path[j] in chars:
                            result = dp(i + (j2 - i), j + 1)
                        else:
                            result = False
                
                memo[(i, j)] = result
                return result
            
            # Literal character
            if c == path[j]:
                result = dp(i + 1, j + 1)
            else:
                result = False
            memo[(i, j)] = result
            return result
        
        def can_match_empty(pattern, i):
            """Check if pattern[i:] can match an empty string."""
            m = len(pattern)
            j = i
            while j < m:
                if pattern[j] == '\\' and j + 1 < m:
                    return False
                if pattern[j] == '?':
                    return False
                if pattern[j] == '[':
                    return False
                if pattern[j] == '*':
                    # Check if this is part of '**'
                    seg_start = j
                    while seg_start > i and pattern[seg_start - 1] != '/':
                        seg_start -= 1
                    seg_end = j
                    while seg_end < m and pattern[seg_end] != '/':
                        seg_end += 1
                    seg = pattern[seg_start:seg_end]
                    if seg == '**':
                        j = seg_end
                        if j < m and pattern[j] == '/':
                            j += 1
                    else:
                        # Regular star, can match zero
                        j += 1
                else:
                    return False
            return True
        
        return dp(0, 0)
    
    return match_full(pattern, path)