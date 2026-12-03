def match(pattern, path):
    def compile_pattern(p):
        # Returns a list of tokens: ('LITERAL', char), ('QUESTION',), ('STAR',), ('DOUBLE_STAR',), ('CLASS', [chars])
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
                    # Check if it's a double star at the end or followed by '/'
                    # "**" matches zero or more whole segments
                    # We need to handle "**" specifically
                    # If it's "**" followed by end or '/', it's a double star
                    if i + 2 >= n or p[i+2] == '/':
                        tokens.append(('DOUBLE_STAR',))
                        i += 2
                        # Skip the following '/' if present
                        if i < n and p[i] == '/':
                            i += 1
                    else:
                        # Single star
                        tokens.append(('STAR',))
                        i += 1
                else:
                    tokens.append(('STAR',))
                    i += 1
            elif c == '[':
                # Parse character class
                j = i + 1
                negated = False
                chars = []
                if j < n and p[j] == '!':
                    negated = True
                    j += 1
                if j < n and p[j] == ']':
                    chars.append(']')
                    j += 1
                while j < n and p[j] != ']':
                    if j + 2 < n and p[j+1] == '-' and p[j+2] != ']':
                        # Range
                        start = p[j]
                        end = p[j+2]
                        # Handle negation inside range? No, standard is [!-] or [-]
                        # But standard glob usually allows [!a-z]
                        # We assume standard behavior: [!...] or [a-z]
                        # If the first char after [ or [! is -, it's a literal dash
                        # But we already handled [!].
                        # Let's just collect ranges.
                        # Actually, simpler: just collect characters and ranges.
                        # But we need to handle the case where '-' is at start or end.
                        # Let's parse carefully.
                        # If we see a-z, we add range.
                        # If we see - at start (after [ or [!]), it's literal.
                        # If we see - at end, it's literal.
                        # If we see x-y, it's range.
                        # Our loop logic:
                        # We are at j. If p[j] is '-', and j==i+1 (after [ or [!]), it's literal.
                        # But we already advanced j past [ and possibly !.
                        # Let's restart logic for class.
                        pass
                    j += 1
                # Re-parse properly
                j = i + 1
                negated = False
                if j < n and p[j] == '!':
                    negated = True
                    j += 1
                class_chars = set()
                while j < n and p[j] != ']':
                    if j + 2 < n and p[j+1] == '-' and p[j+2] != ']':
                        # Range
                        start = p[j]
                        end = p[j+2]
                        for code in range(ord(start), ord(end) + 1):
                            class_chars.add(chr(code))
                        j += 3
                    else:
                        class_chars.add(p[j])
                        j += 1
                if j < n:
                    tokens.append(('CLASS', class_chars, negated))
                    i = j + 1
                else:
                    # No closing bracket, treat as literal
                    tokens.append(('LITERAL', '['))
                    i += 1
            else:
                tokens.append(('LITERAL', c))
                i += 1
        return tokens

    def match_tokens(tokens, path):
        # path is a string, we need to match against tokens
        # We can split path by '/' but '**' complicates things.
        # Better to iterate through path and tokens.
        # However, '**' matches whole segments.
        # Let's split path into segments for easier handling of '**'
        # But we need to handle the case where path is empty or segments are empty.
        # Actually, the problem says "whole path".
        # Let's try a recursive approach or iterative with state.
        
        # Split path into segments
        segments = path.split('/')
        # If path ends with '/', segments will have an empty string at end?
        # "a/b/" -> ['a', 'b', '']
        # But glob usually doesn't match trailing slash unless pattern has it.
        # Let's assume standard behavior: path is a string, split by '/'.
        # If path is empty, segments = ['']
        
        # We need to match tokens against segments.
        # But '*' and '?' match within a segment.
        # '**' matches zero or more segments.
        
        # Let's write a recursive function that takes index in tokens and index in segments.
        # But we need to handle the fact that '*' and '?' match characters, not segments.
        # So we need to match a token against a segment string.
        
        # Helper to match a single token against a segment string
        def match_segment(token, seg):
            if token[0] == 'LITERAL':
                return seg == token[1]
            elif token[0] == 'QUESTION':
                return len(seg) == 1
            elif token[0] == 'STAR':
                # Matches zero or more chars in segment, but not '/'
                # Since seg is a segment (no '/'), it matches any string
                return True
            elif token[0] == 'DOUBLE_STAR':
                # This is handled at segment level, not char level
                return False # Should not be called here
            elif token[0] == 'CLASS':
                if len(seg) != 1:
                    return False
                c = seg[0]
                if token[2]: # negated
                    return c not in token[1]
                else:
                    return c in token[1]
            return False

        # Recursive matching
        def match_segments(t_idx, s_idx):
            # t_idx: current token index
            # s_idx: current segment index
            if t_idx == len(tokens):
                return s_idx == len(segments)
            
            token = tokens[t_idx]
            
            if token[0] == 'DOUBLE_STAR':
                # Matches zero or more segments
                # Try matching zero segments
                if match_segments(t_idx + 1, s_idx):
                    return True
                # Try matching one or more segments
                # We can consume one segment and try again
                if s_idx < len(segments):
                    # We need to match the rest of the pattern against the rest of the segments
                    # But we can also match multiple segments with this double star
                    # So we try to match the next token against the current segment?
                    # No, double star consumes segments.
                    # We can try to match the next token against the current segment (if we treat double star as consuming 0 segments and then matching next token against current segment)
                    # Or we can consume the current segment and try to match the double star again (to consume more)
                    # Actually, standard logic:
                    # ** matches 0 or more segments.
                    # So we can try:
                    # 1. Skip this token (match 0 segments) and try to match rest of tokens against current segment index
                    # 2. Consume current segment and try to match this token again (to match more segments)
                    # But we need to be careful not to infinite loop.
                    # Let's try:
                    # Option A: Match 0 segments -> call match_segments(t_idx+1, s_idx)
                    # Option B: Match 1+ segments -> call match_segments(t_idx, s_idx+1)
                    # But we must ensure we don't match the same segment twice in Option B if we are not careful.
                    # Actually, if we call match_segments(t_idx, s_idx+1), we are saying "this double star matches the current segment and then continues to match more".
                    # This is correct.
                    if match_segments(t_idx, s_idx + 1):
                        return True
                return False
            
            # For other tokens, they must match the current segment
            if s_idx >= len(segments):
                return False
            
            seg = segments[s_idx]
            
            if token[0] == 'STAR':
                # Matches the whole segment (since it can't match '/')
                # So it matches any segment
                return match_segments(t_idx + 1, s_idx + 1)
            
            if token[0] == 'QUESTION':
                if len(seg) == 1:
                    return match_segments(t_idx + 1, s_idx + 1)
                return False
            
            if token[0] == 'CLASS':
                if len(seg) == 1:
                    c = seg[0]
                    if token[2]: # negated
                        if c not in token[1]:
                            return match_segments(t_idx + 1, s_idx + 1)
                    else:
                        if c in token[1]:
                            return match_segments(t_idx + 1, s_idx + 1)
                return False
            
            if token[0] == 'LITERAL':
                if seg == token[1]:
                    return match_segments(t_idx + 1, s_idx + 1)
                return False
            
            return False

        return match_segments(0, 0)

    tokens = compile_pattern(pattern)
    return match_tokens(tokens, path)