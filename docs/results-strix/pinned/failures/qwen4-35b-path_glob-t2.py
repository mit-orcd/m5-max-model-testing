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
                    before_ok = (i == 0 or p[i - 1] == '/')
                    after_ok = (i + 2 >= len(p) or p[i + 2] == '/')
                    if before_ok and after_ok:
                        tokens.append(('globstar',))
                        i += 2
                        # Skip trailing '/' after **
                        if i + 1 < len(p) and p[i + 1] == '/':
                            i += 1
                    else:
                        tokens.append(('star',))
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

    def match_tokens(tokens, ti, path, pi):
        while ti < len(tokens):
            tok = tokens[ti]
            if tok[0] == 'char':
                if pi >= len(path) or path[pi] != tok[1]:
                    return False
                ti += 1
                pi += 1
            elif tok[0] == 'any':
                if pi >= len(path) or path[pi] == '/':
                    return False
                ti += 1
                pi += 1
            elif tok[0] == 'class':
                if pi >= len(path) or path[pi] == '/':
                    return False
                c = path[pi]
                if tok[2]:  # negated
                    if c in tok[1]:
                        return False
                else:
                    if c not in tok[1]:
                        return False
                ti += 1
                pi += 1
            elif tok[0] == 'star':
                # Match zero or more non-'/' characters
                for k in range(pi, len(path) + 1):
                    if k < len(path) and path[k] == '/':
                        break
                    if match_tokens(tokens, ti + 1, path, k):
                        return True
                return False
            elif tok[0] == 'globstar':
                # Match zero or more whole segments
                # Try matching zero segments first
                # If next token expects a char/class/any and current is '/', skip it
                # Actually, let's try all possible splits
                # Try zero segments: skip the globstar
                # But we need to handle the case where ** matches zero segments
                # meaning 'a/**/b' should match 'a/b'
                # The tokens for 'a/**/b' would be: char('a'), globstar, char('b')
                # After matching 'a', pi points to '/', we need to handle that
                # Let's try: at each position where we can skip segments
                # Try matching zero or more segments
                # A segment is a sequence of non-'/' chars
                # We try: skip 0 segments, 1 segment, 2 segments, etc.
                
                # First, handle the case where we're at '/' and ** matches zero segments
                # meaning the '/' before ** and after ** collapse
                # Actually let's think about this differently.
                
                # The path is split by '/'. Let's try all possible segment counts.
                # Current position pi. We try to match remaining tokens after globstar
                # against path starting at pi, skipping 0, 1, 2, ... segments.
                
                # Skip 0 segments:
                # If pi is at start or pi is at '/', we might need to handle boundary
                # Let's just try all positions where we could be after skipping segments
                
                # Try 0 segments: try matching from current position
                # But if current char is '/', and next token expects something,
                # we might need to skip the '/'
                
                # Let me try a different approach: try matching from pi, and also
                # from each position after a '/' (i.e., after skipping segments)
                
                # Try from current position (0 segments skipped)
                if match_tokens(tokens, ti + 1, path, pi):
                    return True
                
                # Try skipping segments: find each '/' and try from after it
                # Also handle the case where pi is at '/' (skip it for 0-segment match)
                start = pi
                if start < len(path) and path[start] == '/':
                    # Try skipping this '/' for zero-segment match
                    if match_tokens(tokens, ti + 1, path, start + 1):
                        return True
                
                # Try 1, 2, 3... segments
                i = start
                while i < len(path):
                    # Find next '/'
                    while i < len(path) and path[i] != '/':
                        i += 1
                    # i is now at '/' or end
                    if i < len(path):
                        # Skip the '/'
                        i += 1
                        # Try matching from here
                        if match_tokens(tokens, ti + 1, path, i):
                            return True
                    else:
                        break
                return False
        # All tokens consumed
        return pi == len(path)

    tokens = parse(pattern)
    return match_tokens(tokens, 0, path, 0)