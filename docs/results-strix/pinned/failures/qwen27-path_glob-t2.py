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
    # Tokenize the pattern into segments and special tokens
    # We'll use dynamic programming / recursive matching with memoization
    
    # First, let's parse the pattern into a list of "parts" where each part is either:
    # - a literal segment (with possible wildcards within)
    # - '**' (double star segment)
    
    # Actually, let's think of this differently. We'll match character by character
    # but with special handling for '/' and '**'.
    
    # Let's use a recursive approach with memoization.
    # State: (pattern_index, path_index)
    
    # But we need to handle '**' specially. Let's first split the pattern by '/'
    # but be careful: '**' is a special segment.
    
    # Alternative approach: convert the pattern into a regex-like structure
    # and then match.
    
    # Let's parse the pattern into a list of segments. Each segment is a string
    # that may contain wildcards. A segment that is exactly '**' is special.
    
    # Parse pattern into segments
    def parse_pattern(pattern):
        segments = []
        current = []
        i = 0
        while i < len(pattern):
            c = pattern[i]
            if c == '\\':
                # Escape: take next character literally
                if i + 1 < len(pattern):
                    current.append(pattern[i + 1])
                    i += 2
                else:
                    current.append(c)
                    i += 1
            elif c == '/':
                segments.append(''.join(current))
                current = []
                i += 1
            else:
                current.append(c)
                i += 1
        segments.append(''.join(current))
        return segments
    
    pattern_segments = parse_pattern(pattern)
    path_segments = path.split('/')
    
    # Now we need to match pattern_segments against path_segments.
    # Each pattern segment can contain wildcards (?, *, [..]) that match within a segment.
    # A pattern segment that is exactly '**' matches zero or more whole path segments.
    
    # Let's define a helper that checks if a single pattern segment matches a single path segment.
    def segment_match(pseg, sseg):
        """Check if pattern segment pseg matches path segment sseg."""
        # Use DP for matching within a segment
        # pseg and sseg are strings without '/'
        m = len(pseg)
        n = len(sseg)
        
        # dp[i][j] = True if pseg[i:] matches sseg[j:]
        dp = [[False] * (n + 1) for _ in range(m + 1)]
        dp[m][n] = True
        
        for i in range(m - 1, -1, -1):
            for j in range(n - 1, -1, -1):
                c = pseg[i]
                if c == '\\':
                    # This shouldn't happen since we already unescaped in parse_pattern
                    # But just in case, treat as literal
                    if i + 1 < m and j < n:
                        dp[i][j] = dp[i + 2][j + 1]
                    else:
                        dp[i][j] = False
                elif c == '?':
                    if j < n:
                        dp[i][j] = dp[i + 1][j + 1]
                    else:
                        dp[i][j] = False
                elif c == '*':
                    # '*' matches zero or more characters
                    # dp[i][j] = dp[i+1][j] (zero chars) or (j < n and dp[i][j+1]) (one more char)
                    dp[i][j] = dp[i + 1][j]
                    if j < n:
                        dp[i][j] = dp[i][j] or dp[i][j + 1]
                elif c == '[':
                    # Parse the character class
                    # Find the closing ']'
                    k = i + 1
                    negate = False
                    if k < m and pseg[k] == '!':
                        negate = True
                        k += 1
                    # Collect characters in the class
                    chars = []
                    while k < m and pseg[k] != ']':
                        # Check for range
                        if k + 2 < m and pseg[k + 1] == '-' and pseg[k + 2] != ']':
                            start_c = pseg[k]
                            end_c = pseg[k + 2]
                            for code in range(ord(start_c), ord(end_c) + 1):
                                chars.append(chr(code))
                            k += 3
                        else:
                            chars.append(pseg[k])
                            k += 1
                    # k should now point to ']'
                    if k < m and pseg[k] == ']':
                        k += 1  # move past ']'
                    else:
                        # Malformed, treat '[' as literal
                        if j < n and sseg[j] == '[':
                            dp[i][j] = dp[i + 1][j + 1]
                        else:
                            dp[i][j] = False
                        continue
                    
                    if j < n:
                        ch = sseg[j]
                        if negate:
                            matched = ch not in chars
                        else:
                            matched = ch in chars
                        dp[i][j] = matched and dp[k][j + 1]
                    else:
                        dp[i][j] = False
                else:
                    # Literal character
                    if j < n and sseg[j] == c:
                        dp[i][j] = dp[i + 1][j + 1]
                    else:
                        dp[i][j] = False
        
        return dp[0][0]
    
    # Now match pattern_segments against path_segments using DP
    # dp[i][j] = True if pattern_segments[i:] matches path_segments[j:]
    P = len(pattern_segments)
    S = len(path_segments)
    
    dp = [[False] * (S + 1) for _ in range(P + 1)]
    dp[P][S] = True
    
    for i in range(P - 1, -1, -1):
        for j in range(S - 1, -1, -1):
            pseg = pattern_segments[i]
            if pseg == '**':
                # '**' matches zero or more whole segments
                # dp[i][j] = dp[i+1][j] (zero segments) or dp[i][j+1] (one more segment)
                dp[i][j] = dp[i + 1][j]
                if j < S:
                    dp[i][j] = dp[i][j] or dp[i][j + 1]
            else:
                # Match this segment against path_segments[j]
                if segment_match(pseg, path_segments[j]):
                    dp[i][j] = dp[i + 1][j + 1]
                else:
                    dp[i][j] = False
    
    return dp[0][0]