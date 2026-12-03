def match(pattern, path):
    def parse_char_class(s, i):
        # s[i] == '['
        i += 1
        negate = False
        if i < len(s) and s[i] == '!':
            negate = True
            i += 1
        ranges = []
        while i < len(s) and s[i] != ']':
            if s[i] == '\\' and i + 1 < len(s):
                c = s[i+1]
                ranges.append((c, c))
                i += 2
            else:
                c = s[i]
                if i + 2 < len(s) and s[i+1] == '-' and s[i+2] != ']':
                    start = c
                    end = s[i+2]
                    ranges.append((start, end))
                    i += 3
                else:
                    ranges.append((c, c))
                    i += 1
        # s[i] == ']'
        i += 1
        return (ranges, negate), i

    def char_in_class(c, ranges, negate):
        matched = False
        for (start, end) in ranges:
            if start <= c <= end:
                matched = True
                break
        return matched != negate

    def tokenize(s):
        tokens = []
        i = 0
        n = len(s)
        while i < n:
            c = s[i]
            if c == '\\' and i + 1 < n:
                tokens.append(('char', s[i+1]))
                i += 2
            elif c == '?':
                tokens.append(('q', None))
                i += 1
            elif c == '*':
                if i + 1 < n and s[i+1] == '*':
                    # Check if it's a segment **
                    if i + 2 < n and s[i+2] == '/':
                        tokens.append(('seg', None))
                        i += 3
                    elif i + 2 == n:
                        tokens.append(('seg', None))
                        i += 2
                    else:
                        tokens.append(('star', None))
                        i += 1
                else:
                    tokens.append(('star', None))
                    i += 1
            elif c == '[':
                cls, i = parse_char_class(s, i)
                tokens.append(('class', cls))
            elif c == '/':
                tokens.append(('slash', None))
                i += 1
            else:
                tokens.append(('char', c))
                i += 1
        return tokens

    def match_tokens(tokens, path):
        # DP approach
        # dp[i] = set of positions in path that can be matched after processing tokens[0..i-1]
        dp = [set() for _ in range(len(tokens) + 1)]
        dp[0].add(0)
        for i in range(len(tokens)):
            tok = tokens[i]
            for pos in dp[i]:
                if tok[0] == 'char':
                    if pos < len(path) and path[pos] == tok[1]:
                        dp[i+1].add(pos + 1)
                elif tok[0] == 'q':
                    if pos < len(path) and path[pos] != '/':
                        dp[i+1].add(pos + 1)
                elif tok[0] == 'star':
                    # Match zero or more non-slash chars
                    dp[i+1].add(pos)  # zero chars
                    j = pos
                    while j < len(path) and path[j] != '/':
                        dp[i+1].add(j + 1)
                        j += 1
                elif tok[0] == 'class':
                    ranges, negate = tok[1]
                    if pos < len(path) and path[pos] != '/' and char_in_class(path[pos], ranges, negate):
                        dp[i+1].add(pos + 1)
                elif tok[0] == 'slash':
                    if pos < len(path) and path[pos] == '/':
                        dp[i+1].add(pos + 1)
                elif tok[0] == 'seg':
                    # Match zero or more segments
                    # Option 1: match zero segments (consume nothing, but need to handle following slash)
                    # This is tricky; we need to consider that ** can match zero segments
                    # So we can either:
                    # - Match zero segments: stay at pos, but the next token should handle it
                    # - Match one or more segments: consume segments until we can't
                    # For zero segments:
                    dp[i+1].add(pos)
                    # For one or more segments:
                    # We need to consume segments (path[pos:] until end or until we can match remaining tokens)
                    # This is complex; let's handle it by allowing the seg to consume any number of segments
                    # and then check if the remaining tokens can match
                    # Actually, the standard approach is:
                    # ** matches zero or more segments
                    # So we can try matching 0, 1, 2, ... segments
                    # But this is expensive; instead, we can use the fact that ** is followed by / or end
                    # Let's handle it differently:
                    # ** can match:
                    # - Zero segments: pos stays the same (but we need to handle the slash after **)
                    # - One or more segments: consume segments
                    # Since the tokenization already handled the slash after **, we need to think about this
                    # Actually, looking at the tokenization, 'a/**/b' becomes ['a', '/', 'seg', 'b']
                    # Wait, no. Let me re-examine the tokenization.
                    # 'a/**/b' -> tokens: 'a', '/', 'seg', 'b'
                    # But 'seg' should match zero or more segments, so 'a/b' should match.
                    # The issue is that 'seg' in 'a/**/b' is between two slashes, but in 'a/b', there's no slash.
                    # So 'seg' needs to handle the case where it matches zero segments.
                    # Let me reconsider the tokenization.
                    # Actually, I think the tokenization is wrong. Let me fix it.
                    # 'a/**/b' should be tokenized as: 'a', '/', '**', '/', 'b'
                    # But '**' as a segment means it matches zero or more segments.
                    # So 'a/**/b' matches 'a/b' (zero segments) and 'a/x/y/b' (two segments).
                    # The problem is that in 'a/b', there's no slash between 'a' and 'b', but in the pattern, there is.
                    # So '**' needs to be able to match zero segments, which means the slashes around it need to be handled.
                    # This is getting complicated. Let me use a different approach.
                    pass
        return len(path) in dp[len(tokens)]

    # Actually, the above approach is getting too complicated with the seg token.
    # Let me use a recursive approach with memoization instead.

    def match_recursive(tokens, path, ti, pi, memo):
        if (ti, pi) in memo:
            return memo[(ti, pi)]
        if ti == len(tokens):
            result = pi == len(path)
            memo[(ti, pi)] = result
            return result
        tok = tokens[ti]
        if tok[0] == 'char':
            if pi < len(path) and path[pi] == tok[1]:
                result = match_recursive(tokens, path, ti + 1, pi + 1, memo)
            else:
                result = False
        elif tok[0] == 'q':
            if pi < len(path) and path[pi] != '/':
                result = match_recursive(tokens, path, ti + 1, pi + 1, memo)
            else:
                result = False
        elif tok[0] == 'star':
            # Match zero or more non-slash chars
            result = False
            # Try matching 0, 1, 2, ... chars
            for j in range(pi, len(path) + 1):
                if j > pi and path[j-1] == '/':
                    break
                if match_recursive(tokens, path, ti + 1, j, memo):
                    result = True
                    break
        elif tok[0] == 'class':
            ranges, negate = tok[1]
            if pi < len(path) and path[pi] != '/' and char_in_class(path[pi], ranges, negate):
                result = match_recursive(tokens, path, ti + 1, pi + 1, memo)
            else:
                result = False
        elif tok[0] == 'slash':
            if pi < len(path) and path[pi] == '/':
                result = match_recursive(tokens, path, ti + 1, pi + 1, memo)
            else:
                result = False
        elif tok[0] == 'seg':
            # Match zero or more segments
            # A segment is a sequence of non-slash chars followed by a slash (or end)
            # ** matches zero or more segments
            result = False
            # Try matching 0, 1, 2, ... segments
            # For 0 segments: just move to next token
            if match_recursive(tokens, path, ti + 1, pi, memo):
                result = True
            else:
                # Try matching 1 or more segments
                # A segment is: non-slash chars, then a slash
                # So we need to find positions where we can split
                j = pi
                while j < len(path):
                    if path[j] == '/':
                        # We've consumed a segment (pi to j), now try matching from j+1
                        if match_recursive(tokens, path, ti + 1, j + 1, memo):
                            result = True
                            break
                    j += 1
        memo[(ti, pi)] = result
        return result

    tokens = tokenize(pattern)
    memo = {}
    return match_recursive(tokens, path, 0, 0, memo)