def match(pattern, path):
    def parse(p):
        tokens = []
        i = 0
        while i < len(p):
            if p[i] == '\\':
                i += 1
                if i < len(p):
                    tokens.append(('char', p[i]))
            elif p[i] == '*':
                if i + 1 < len(p) and p[i + 1] == '*':
                    # Check if it's a standalone ** segment
                    before = (i == 0 or p[i - 1] == '/')
                    after = (i + 2 == len(p) or p[i + 2] == '/')
                    if before and after:
                        tokens.append(('globstar',))
                        i += 2
                        # Skip the trailing '/' if present
                        if i + 1 < len(p) and p[i + 1] == '/':
                            i += 1
                    else:
                        tokens.append(('star',))
                        i += 1
                else:
                    tokens.append(('star',))
                    i += 1
            elif p[i] == '?':
                tokens.append(('any',))
                i += 1
            elif p[i] == '[':
                i += 1
                negate = False
                if i < len(p) and p[i] == '!':
                    negate = True
                    i += 1
                chars = set()
                first = True
                while i < len(p) and (p[i] != ']' or first):
                    first = False
                    if p[i] == '\\':
                        i += 1
                        if i < len(p):
                            chars.add(p[i])
                            i += 1
                    elif i + 2 < len(p) and p[i + 1] == '-' and p[i + 2] != ']':
                        lo = p[i]
                        hi = p[i + 2]
                        for c in range(ord(lo), ord(hi) + 1):
                            chars.add(chr(c))
                        i += 3
                    else:
                        chars.add(p[i])
                        i += 1
                if i < len(p):
                    i += 1  # skip ']'
                tokens.append(('class', chars, negate))
            else:
                tokens.append(('char', p[i]))
                i += 1
        return tokens

    def match_tokens(tokens, ti, path_parts, pi):
        if ti == len(tokens) and pi == len(path_parts):
            return True
        if ti >= len(tokens):
            return False

        tok = tokens[ti]

        if tok[0] == 'globstar':
            # Try matching zero or more segments
            for skip in range(pi, len(path_parts) + 1):
                if match_tokens(tokens, ti + 1, path_parts, skip):
                    return True
            return False

        if pi >= len(path_parts):
            return False

        seg = path_parts[pi]

        if tok[0] == 'char':
            if len(seg) >= 1 and seg[0] == tok[1]:
                return match_tokens(tokens, ti + 1, path_parts, pi + 1)
            return False

        if tok[0] == 'any':
            if len(seg) >= 1:
                return match_tokens(tokens, ti + 1, path_parts, pi + 1)
            return False

        if tok[0] == 'class':
            _, chars, negate = tok
            if len(seg) >= 1:
                c = seg[0]
                if negate:
                    if c not in chars:
                        return match_tokens(tokens, ti + 1, path_parts, pi + 1)
                else:
                    if c in chars:
                        return match_tokens(tokens, ti + 1, path_parts, pi + 1)
            return False

        if tok[0] == 'star':
            # Match zero or more characters within the current segment
            for length in range(len(seg), -1, -1):
                if match_tokens(tokens, ti + 1, path_parts[:pi] + [seg[:length]] + path_parts[pi+1:], pi + 1) if False else False:
                    pass
            # Actually, star matches within a segment, so we need to handle it differently
            # Let me reconsider the approach
            return False

        return False

    # The above approach with star is wrong. Let me redo with a cleaner recursive approach.
    # I'll use a different strategy: match token list against path string with position tracking.

    def match_here(tokens, ti, path, pi):
        """Match tokens[ti:] against path[pi:], where path is the full path string."""
        if ti == len(tokens):
            return pi == len(path)

        tok = tokens[ti]

        if tok[0] == 'globstar':
            # ** matches zero or more complete segments
            # Try skipping 0, 1, 2, ... segments from current position
            # Current position pi should be at start of a segment (or after a '/')
            pos = pi
            while True:
                if match_here(tokens, ti + 1, path, pos):
                    return True
                # Find next '/' from pos
                idx = path.find('/', pos)
                if idx == -1:
                    break
                pos = idx + 1
            return False

        if pi >= len(path):
            # No more path characters
            # star can match zero chars, but char/any/class need a character
            if tok[0] == 'star':
                return match_here(tokens, ti + 1, path, pi)
            return False

        if tok[0] == 'char':
            if path[pi] == tok[1]:
                return match_here(tokens, ti + 1, path, pi + 1)
            return False

        if tok[0] == 'any':
            if path[pi] != '/':
                return match_here(tokens, ti + 1, path, pi + 1)
            return False

        if tok[0] == 'class':
            _, chars, negate = tok
            c = path[pi]
            if c == '/':
                return False
            if negate:
                if c not in chars:
                    return match_here(tokens, ti + 1, path, pi + 1)
            else:
                if c in chars:
                    return match_here(tokens, ti + 1, path, pi + 1)
            return False

        if tok[0] == 'star':
            # Match zero or more non-'/' characters
            for length in range(len(path) - pi, -1, -1):
                if pi + length <= len(path):
                    # Check no '/' in the matched portion
                    if '/' not in path[pi:pi + length]:
                        if match_here(tokens, ti + 1, path, pi + length):
                            return True
            return False

        return False

    tokens = parse(pattern)
    return match_here(tokens, 0, path, 0)