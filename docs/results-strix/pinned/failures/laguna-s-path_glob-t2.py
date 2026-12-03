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
                tokens.append(('q',))
                i += 1
            elif c == '*':
                if i + 1 < n and s[i+1] == '*':
                    # Check if it's ** as a segment
                    if i == 0 or s[i-1] == '/':
                        if i + 2 >= n or s[i+2] == '/':
                            tokens.append(('dd',))
                            i += 2
                            continue
                tokens.append(('s',))
                i += 1
            elif c == '[':
                (ranges, negate), i = parse_char_class(s, i)
                tokens.append(('class', ranges, negate))
            elif c == '/':
                tokens.append(('sep',))
                i += 1
            else:
                tokens.append(('char', c))
                i += 1
        return tokens

    def match_tokens(tokens, path):
        # tokens: list of pattern tokens
        # path: string to match
        # Returns True if entire path matches
        # We'll use a recursive approach with memoization
        from functools import lru_cache

        @lru_cache(maxsize=None)
        def dp(ti, pi):
            # ti: token index, pi: path index
            if ti == len(tokens):
                return pi == len(path)
            tok = tokens[ti]
            if tok[0] == 'sep':
                if pi < len(path) and path[pi] == '/':
                    return dp(ti + 1, pi + 1)
                return False
            elif tok[0] == 'char':
                if pi < len(path) and path[pi] == tok[1]:
                    return dp(ti + 1, pi + 1)
                return False
            elif tok[0] == 'q':
                if pi < len(path) and path[pi] != '/':
                    return dp(ti + 1, pi + 1)
                return False
            elif tok[0] == 's':
                # Match zero or more non-slash chars
                # Try matching 0, 1, 2, ... chars
                # But we need to be careful with the next token
                # If next token is sep, we can stop at any point before a slash
                # Otherwise, we can consume until slash or end
                # We'll try all possibilities
                # First, check if we can match zero chars
                if dp(ti + 1, pi):
                    return True
                # Try consuming one char at a time
                j = pi
                while j < len(path) and path[j] != '/':
                    if dp(ti + 1, j + 1):
                        return True
                    j += 1
                return False
            elif tok[0] == 'class':
                ranges = tok[1]
                negate = tok[2]
                if pi < len(path) and path[pi] != '/' and char_in_class(path[pi], ranges, negate):
                    return dp(ti + 1, pi + 1)
                return False
            elif tok[0] == 'dd':
                # ** matches zero or more segments
                # This means it can match:
                # - zero segments (nothing)
                # - one or more segments (each segment is non-slash chars followed by /)
                # We need to handle this carefully
                # The ** token is always preceded by / and followed by /
                # So the pattern is like .../ **/ ...
                # We can match:
                # - zero segments: skip the ** and the following /
                # - one or more segments: consume segments until we can match the rest
                
                # First, try matching zero segments
                # This means we skip the ** token and the next sep token
                if ti + 1 < len(tokens) and tokens[ti + 1][0] == 'sep':
                    if dp(ti + 2, pi):
                        return True
                else:
                    # ** at the end
                    if dp(ti + 1, pi):
                        return True
                
                # Try matching one or more segments
                # Each segment is: non-slash chars followed by /
                # We consume segments until we can match the rest
                j = pi
                while j < len(path):
                    if path[j] == '/':
                        # We've consumed a segment, try matching from here
                        if ti + 1 < len(tokens) and tokens[ti + 1][0] == 'sep':
                            if dp(ti + 2, j + 1):
                                return True
                        else:
                            if dp(ti + 1, j + 1):
                                return True
                    j += 1
                return False
            return False

        return dp(0, 0)

    tokens = tokenize(pattern)
    return match_tokens(tokens, path)