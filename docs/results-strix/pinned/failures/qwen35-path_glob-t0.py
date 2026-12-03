```python
def match(pattern, path):
    def compile_pattern(p):
        tokens = []
        i = 0
        n = len(p)
        while i < n:
            c = p[i]
            if c == '\\':
                if i + 1 < n:
                    tokens.append(('LITERAL', p[i+1]))
                    i += 2
                else:
                    tokens.append(('LITERAL', '\\'))
                    i += 1
            elif c == '?':
                tokens.append(('QUESTION',))
                i += 1
            elif c == '*':
                if i + 1 < n and p[i+1] == '*':
                    # Check if it's a double star segment
                    # We need to ensure it's exactly '**' as a segment
                    # Find the end of this star sequence
                    j = i
                    while j < n and p[j] == '*':
                        j += 1
                    # Check boundaries: must be start/end or surrounded by '/'
                    start_ok = (i == 0) or (p[i-1] == '/')
                    end_ok = (j == n) or (p[j] == '/')
                    if start_ok and end_ok:
                        tokens.append(('DOUBLESTAR',))
                        i = j
                        continue
                # Single star
                tokens.append(('STAR',))
                i += 1
            elif c == '[':
                # Parse character class
                j = i + 1
                negated = False
                if j < n and p[j] == '!':
                    negated = True
                    j += 1
                if j < n and p[j] == ']':
                    j += 1
                # Collect characters and ranges
                chars = set()
                while j < n and p[j] != ']':
                    if j + 2 < n and p[j+1] == '-' and p[j+2] != ']':
                        # Range
                        start_char = p[j]
                        end_char = p[j+2]
                        # Handle escaped chars inside range if needed, but spec says backslash escapes next char
                        # Assuming standard behavior: backslash inside class is literal
                        # But we need to handle the case where '-' is escaped or at start/end
                        # Simple implementation: just add range
                        for code in range(ord(start_char), ord(end_char) + 1):
                            chars.add(chr(code))
                        j += 3
                    else:
                        chars.add(p[j])
                        j += 1
                if j < n:
                    tokens.append(('CLASS', chars, negated))
                    i = j + 1
                else:
                    # No closing bracket, treat as literal
                    tokens.append(('LITERAL', '['))
                    i += 1
            else:
                tokens.append(('LITERAL', c))
                i += 1
        return tokens

    def match_segment(segment, tokens, start_idx):
        # Match a single path segment (no slashes) against tokens
        # Returns (matched, next_token_idx)
        seg_len = len(segment)
        seg_idx = 0
        tok_idx = start_idx
        
        while seg_idx < seg_len and tok_idx < len(tokens):
            tok = tokens[tok_idx]
            if tok[0] == 'LITERAL':
                if seg_idx < seg_len and segment[seg_idx] == tok[1]:
                    seg_idx += 1
                    tok_idx += 1
                else:
                    return False, tok_idx
            elif tok[0] == 'QUESTION':
                if seg_idx < seg_len:
                    seg_idx += 1
                    tok_idx += 1
                else:
                    return False, tok_idx
            elif tok[0] == 'STAR':
                # Match zero or more chars (but not '/')
                # Greedy or non-greedy? We need to find if there exists a match.
                # Try matching 0 chars, then 1, etc.
                # Optimization: try to match as much as possible?
                # Actually, we need to see if the rest of the pattern can match the rest of the segment.
                # Since STAR cannot match '/', it just consumes chars in the segment.
                # We can try all possibilities.
                for k in range(seg_len - seg_idx + 1):
                    # Try matching k chars with this star
                    # Then check if rest of pattern matches rest of segment
                    if match_segment(segment, tokens, tok_idx + 1, seg_idx + k):
                        return True, tok_idx + 1
                return False, tok_idx
            elif tok[0] == 'DOUBLESTAR':
                # This token should not appear in a single segment match context
                # because ** matches whole segments.
                # If we encounter ** here, it's a mismatch for a single segment.
                return False, tok_idx
            elif tok[0] == 'CLASS':
                if seg_idx < seg_len:
                    c = segment[seg_idx]
                    in_class = c in tok[1]
                    if tok[2]: # negated
                        in_class = not in_class
                    if in_class:
                        seg_idx += 1
                        tok_idx += 1
                    else:
                        return False, tok_idx
                else:
                    return False, tok_idx
        
        if seg_idx == seg_len and tok_idx == len(tokens):
            return True, tok_idx
        return False, tok_idx

    def match_segment_recursive(segment, tokens, start_idx):
        # Helper for double star logic
        seg_len = len(segment)
        seg_idx = 0
        tok_idx = start_idx
        
        while seg_idx < seg_len and tok_idx < len(tokens):
            tok = tokens[tok_idx]
            if tok[0] == 'LITERAL':
                if seg_idx < seg_len and segment[seg_idx] == tok[1]:
                    seg_idx += 1
                    tok_idx += 1
                else:
                    return False, tok_idx
            elif tok[0] == 'QUESTION':
                if seg_idx < seg_len:
                    seg_idx += 1
                    tok_idx += 1
                else:
                    return False, tok_idx
            elif tok[0] == 'STAR':
                # Match zero or more chars
                for k in range(seg_len - seg_idx + 1):
                    if match_segment_recursive(segment, tokens, tok_idx + 1, seg_idx + k):
                        return True, tok_idx + 1
                return False, tok_idx
            elif tok[0] == 'DOUBLESTAR':
                # ** matches zero or more whole segments.
                # But we are inside a segment match? No, ** is handled at path level.
                # If we are here, it's an error in logic or we need to handle it.
                # Actually, ** should be handled before splitting segments.
                return False, tok_idx
            elif tok[0] == 'CLASS':
                if seg_idx < seg_len:
                    c = segment[seg_idx]
                    in_class = c in tok[1]
                    if tok[2]:
                        in_class = not in_class
                    if in_class:
                        seg_idx += 1
                        tok_idx += 1
                    else:
                        return False, tok_idx
                else:
                    return False, tok_idx
        
        if seg_idx == seg_len and tok_idx == len(tokens):
            return True, tok_idx
        return False, tok_idx

    # Main matching logic
    tokens = compile_pattern(pattern)
    segments = path.split('/')
    
    def match_path(seg_idx, tok_idx):
        # seg_idx: current segment index in segments
        # tok_idx: current token index in tokens
        
        if seg_idx == len(segments):
            # Check if all tokens are consumed
            return tok_idx == len(tokens)
        
        if tok_idx == len(tokens):
            # No more tokens but segments remain
            return False
        
        tok = tokens[tok_idx]
        
        if tok[0] == 'DOUBLESTAR':
            # ** matches zero or more whole segments
            # Option 1: Match zero segments (skip this token, stay at same segment)
            if match_path(seg_idx, tok_idx + 1):
                return True
            # Option 2: Match one or more segments
            # We can consume one segment and try again with ** (to match more)
            # Or consume one segment and move to next token
            # Actually, ** can match multiple segments.
            # Strategy: Try matching 0 segments (already done), then try matching 1+ segments.
            # To match 1+ segments, we can either:
            # 1. Consume the current segment and stay on ** (to match more)
            # 2. Consume the current segment and move to next token (if ** matched exactly one)
            # But ** is greedy? No, we need to find if ANY match exists.
            
            # Let's try: consume current segment, then either stay on ** or move on
            # But we need to be careful not to infinite loop.
            # Standard approach:
            # - Try matching 0 segments: match_path(seg_idx, tok_idx+1)
            # - Try matching 1+ segments:
            #   - Consume current segment, then try to match rest with ** (to match more)
            #   - OR consume current segment, then try to match rest with next token
            
            # Actually, simpler: ** matches a sequence of segments.
            # We can iterate: try matching 0 segments, then 1, then 2, etc.
            # But that's inefficient. Better:
            # - Try to match the rest of the pattern starting from seg_idx (0 segments)
            # - If that fails, consume current segment and try again with ** (to match more)
            # - If that fails, consume current segment and try with next token
            
            # Let's implement:
            # 1. Try matching rest of pattern from seg_idx (0 segments matched by **)
            if match_path(seg_idx, tok_idx + 1):
                return True
            
            # 2. Try matching current segment as part of **
            # We can either:
            # a) Consume current segment and stay on ** (to match more segments)
            # b) Consume current segment and move to next token (if ** matched exactly one segment)
            
            # But wait, if we move to next token, we are treating ** as matching exactly one segment.
            # That's valid.
            
            # So:
            # Try staying on ** and consuming current segment
            if match_path(seg_idx + 1, tok_idx):
                return True
            
            # Try moving to next token and consuming current segment
            if match_path(seg_idx + 1, tok_idx + 1):
                return True
            
            return False
        
        elif tok[0] == 'STAR':
            # Single star matches zero or more chars in current segment
            segment = segments[seg_idx]
            # Try matching k chars (0 to len(segment))
            for k in range(len(segment) + 1):
                # Match k chars with *, then try to match rest of pattern with rest of segment
                if match_segment_recursive(segment, tokens, tok_idx + 1, k):
                    return True
            return False
        
        else:
            # Literal, Question, Class
            segment = segments[seg_idx]
            # Check if the token matches the whole segment?
            # No, the token matches a part of the segment?
            # Wait, the pattern is split into tokens, but the path is split into segments.
            # The pattern tokens can match within a segment or span multiple segments?
            # No, ** is the only thing that spans segments.
            # Other tokens (LITERAL, ?, *, CLASS) match within a segment.
            # But a single token might not match the whole segment.
            # We need to match the segment against the sequence of tokens starting at tok_idx.
            # But the segment might be matched by multiple tokens?
            # Example: pattern "a/b" -> tokens: LITERAL('a'), LITERAL('/'), LITERAL('b')?
            # No, we split by '/' in the pattern?
            # Actually, the pattern is not split by '/' in the tokenization.
            # We need to handle '/' as a separator in the pattern.
            # But the problem says: "Paths are separated by '/'".
            # And "**" matches whole segments.
            # So we need to split the pattern by '/' as well, but handle '**' specially.
            pass

    # Let's re-think the approach.
    # Split pattern by '/' but keep '**' as a special token.
    # Actually, the pattern might have '/' inside a character class? No, class never matches '/'.
    # So we can split the pattern by '/' to get segments.
    # But we need to handle '**' correctly.
    
    # Better approach:
    # Split the path into segments.
    # Split the pattern into segments, but handle '**' as a special segment.
    # A pattern segment is a string that may contain '?', '*', '[...]', etc.
    # But '**' is a special segment that matches zero or more path segments.
    
    # Let's split the pattern by '/' but merge consecutive '*' into '**' if they are isolated.
    # Actually, the spec says: "A path segment that is exactly '**' matches zero or more whole segments".
    # So we need to identify segments in the pattern that are exactly '**'.
    
    # Split pattern by '/'
    pattern_segments = pattern.split('/')
    
    # Now, we need to match path_segments against pattern_segments.
    # But pattern_segments might contain '**' which matches multiple path_segments.
    
    def match_segments(p_idx, s_idx):
        # p_idx: index in pattern_segments
        # s_idx: index in path_segments
        
        if p_idx == len(pattern_segments):
            return s_idx == len(path_segments)
        
        if s_idx == len(path_segments):
            return False
        
        p_seg = pattern_segments[p_idx]
        s_seg = path_segments[s_idx]
        
        if p_seg == '**':
            # Match zero or more segments
            # Option 1: Match zero segments (skip this pattern segment, stay at same path segment)
            if match_segments(p_idx + 1, s_idx):
                return True
            # Option 2: Match one or more segments
            # We can consume the current path segment and try again with ** (to match more)
            # Or consume the current path segment and move to next pattern segment
            # But we need to try all possibilities.
            
            # Try matching current path segment as part of **
            # We can either:
            # a) Stay on ** and consume current path segment
            # b) Move to next pattern segment and consume current path segment
            
            # a)
            if match_segments(p_idx, s_idx + 1):
                return True
            # b)
            if match_segments(p_idx + 1, s_idx + 1):
                return True
            
            return False
        
        else:
            # Match p_seg against s_seg
            # p_seg is a glob pattern for a single segment
            # s_seg is a single path segment
            return match_segment_glob(p_seg, s_seg)
    
    def match_segment_glob(p_seg, s_seg):
        # Match a glob pattern (p_seg) against a single segment (s_seg)
        # p_seg can contain '?', '*', '[...]', literals, and escaped chars.
        # But note: '*' in a segment pattern matches zero or more chars (but not '/')
        # Since s_seg has no '/', '*' matches zero or more chars in s_seg.
        
        # We need to implement a simple glob matcher for a single segment.
        # We can use recursion or iteration.
        
        p_idx = 0
        s_idx = 0
        p_len = len(p_seg)
        s_len = len(s_seg)
        
        # We need to handle '*' which can match multiple chars.
        # We'll use a backtracking approach.
        
        def backtrack(p_i, s_i):
            if p_i == p_len:
                return s_i == s_len
            
            if s_i == s_len:
                # Check if remaining pattern can match empty string
                # Only '*' can match empty string.
                # If we have a '*' at p_i, we can skip it and match empty.
                # But we need to check if all remaining are '*'
                while p_i < p_len and p_seg[p_i] == '*':
                    p_i += 1
                return p_i == p_len
            
            p_char = p_seg[p_i]
            
            if p_char == '\\':
                # Escaped char
                if p_i + 1 < p_len:
                    next_char = p_seg[p_i+1]
                    if s_i < s_len and s_seg[s_i] == next_char:
                        return backtrack(p_i + 2, s_i + 1)
                    else:
                        return False
                else:
                    return False
            
            elif p_char == '?':
                if s_i < s_len:
                    return backtrack(p_i + 1, s_i + 1)
                else:
                    return False
            
            elif p_char == '*':
                # Match zero or more chars
                # Try matching 0 chars
                if backtrack(p_i + 1, s_i):
                    return True
                # Try matching 1 or more chars
                if s_i < s_len:
                    if backtrack(p_i, s_i + 1):
                        return True
                return False
            
            elif p_char == '[':
                # Parse character class
                j = p_i + 1
                negated = False
                if j < p_len and p_seg[j] == '!':
                    negated = True
                    j += 1
                if j < p_len and p_seg[j] == ']':
                    j += 1
                
                chars = set()
                while j < p_len and p_seg[j] != ']':
                    if j + 2 < p_len and p_seg[j+1] == '-' and p_seg[j+2] != ']':
                        start_char = p_seg[j]
                        end_char = p_seg[j+2]
                        for code in range(ord(start_char), ord(end_char) + 1):
                            chars