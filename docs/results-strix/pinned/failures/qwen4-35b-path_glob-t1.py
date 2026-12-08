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
                        # Skip trailing '/' after **
                        if i + 1 < len(p) and p[i + 1] == '/':
                            i += 1
                    else:
                        tokens.append(('star',))
                else:
                    tokens.append(('star',))
                i += 1
            elif p[i] == '?':
                tokens.append(('qmark',))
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

    def split_path(path):
        if path == '':
            return ['']
        return path.split('/')

    tokens = parse(pattern)
    segments = split_path(path)

    # Split tokens into groups by globstar
    # Each group is a list of tokens that should match one segment
    groups = []
    current = []
    has_globstar = False
    for t in tokens:
        if t[0] == 'globstar':
            groups.append((current, True))
            current = []
            has_globstar = True
        else:
            current.append(t)
    groups.append((current, False))

    # If pattern has no globstar, it should match exactly one segment
    # Actually, let's use a recursive approach

    def match_tokens_to_segment(tokens, seg):
        """Match tokens against a single segment (no '/' in seg). Returns True/False."""
        if not tokens:
            return seg == ''
        t = tokens[0]
        if t[0] == 'char':
            return seg and seg[0] == t[1] and match_tokens_to_segment(tokens[1:], seg[1:])
        elif t[0] == 'qmark':
            return seg and seg[0] != '/' and match_tokens_to_segment(tokens[1:], seg[1:])
        elif t[0] == 'class':
            _, chars, negate = t
            if not seg or seg[0] == '/':
                return False
            if negate:
                return seg[0] not in chars and match_tokens_to_segment(tokens[1:], seg[1:])
            else:
                return seg[0] in chars and match_tokens_to_segment(tokens[1:], seg[1:])
        elif t[0] == 'star':
            # Try matching 0, 1, 2, ... characters
            for i in range(len(seg) + 1):
                if seg[i:i+1] == '/':
                    break
                if match_tokens_to_segment(tokens[1:], seg[i:]):
                    return True
            return False
        return False

    def match_recursive(tokens, segs):
        if not tokens:
            return len(segs) == 0
        t = tokens[0]
        if t[0] == 'globstar':
            # ** matches zero or more segments
            # Try matching 0, 1, 2, ... segments
            for i in range(len(segs) + 1):
                if match_recursive(tokens[1:], segs[i:]):
                    return True
            return False
        else:
            # Need to match one segment
            if not segs:
                return False
            # Collect all tokens until next globstar or end
            seg_tokens = []
            idx = 1
            while idx < len(tokens) and tokens[idx][0] != 'globstar':
                seg_tokens.append(tokens[idx])
                idx += 1
            if not match_tokens_to_segment(seg_tokens, segs[0]):
                return False
            return match_recursive(tokens[idx:], segs[1:])

    return match_recursive(tokens, segments)