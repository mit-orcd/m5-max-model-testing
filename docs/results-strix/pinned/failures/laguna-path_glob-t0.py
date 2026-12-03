def match(pattern, path):
    def parse_pattern(p):
        tokens = []
        i = 0
        while i < len(p):
            if p[i] == '\\':
                if i + 1 < len(p):
                    tokens.append(('literal', p[i + 1]))
                    i += 2
                else:
                    tokens.append(('literal', p[i]))
                    i += 1
            elif p[i] == '[':
                j = i + 1
                if j < len(p) and p[j] == '!':
                    negate = True
                    j += 1
                else:
                    negate = False
                chars = []
                while j < len(p) and p[j] != ']':
                    if j + 2 < len(p) and p[j + 1] == '-':
                        chars.append((p[j], p[j + 2]))
                        j += 3
                    else:
                        chars.append((p[j], p[j]))
                        j += 1
                if j < len(p) and p[j] == ']':
                    j += 1
                tokens.append(('char_class', chars, negate))
                i = j
            elif p[i] == '?':
                tokens.append(('question',))
                i += 1
            elif p[i] == '*':
                tokens.append(('star',))
                i += 1
            elif p[i] == '/':
                tokens.append(('slash',))
                i += 1
            else:
                tokens.append(('literal', p[i]))
                i += 1
        return tokens

    def match_char_class(c, chars, negate):
        for (start, end) in chars:
            if start <= c <= end:
                return not negate
        return negate

    def match_segment(tokens, seg):
        n = len(tokens)
        m = len(seg)
        dp = [[False] * (m + 1) for _ in range(n + 1)]
        dp[0][0] = True
        for i in range(1, n + 1):
            if tokens[i - 1][0] == 'star':
                dp[i][0] = dp[i - 1][0]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                tok = tokens[i - 1]
                if tok[0] == 'literal':
                    dp[i][j] = dp[i - 1][j] and seg[j - 1] == tok[1]
                elif tok[0] == 'question':
                    dp[i][j] = dp[i - 1][j - 1]
                elif tok[0] == 'char_class':
                    dp[i][j] = dp[i - 1][j - 1] and match_char_class(seg[j - 1], tok[1], tok[2])
                elif tok[0] == 'star':
                    dp[i][j] = dp[i - 1][j] or dp[i][j - 1]
        return dp[n][m]

    def match_double_star(tokens, segs, seg_idx, tok_idx):
        while tok_idx < len(tokens) and tokens[tok_idx][0] == 'star':
            tok_idx += 1
        if tok_idx >= len(tokens):
            return seg_idx == len(segs)
        next_tok = tokens[tok_idx]
        if next_tok[0] == 'slash':
            return seg_idx < len(segs) and match_segment(tokens[tok_idx + 1:tok_idx + 2], segs[seg_idx]) and match_double_star(tokens, segs, seg_idx + 1, tok_idx + 2)
        for i in range(seg_idx, len(segs)):
            if match_segment(tokens[tok_idx:], segs[i]):
                if match_double_star(tokens, segs, i + 1, tok_idx):
                    return True
        return False

    path_segs = path.split('/')
    pattern_tokens = parse_pattern(pattern)
    if '**' in pattern:
        double_star_idx = None
        for i, tok in enumerate(pattern_tokens):
            if tok == ('star',):
                if i + 1 < len(pattern_tokens) and pattern_tokens[i + 1] == ('slash',):
                    double_star_idx = i
                    break
        if double_star_idx is not None:
            return match_double_star(pattern_tokens, path_segs, 0, 0)
    else:
        pattern_segs = []
        current = []
        for tok in pattern_tokens:
            if tok == ('slash',):
                pattern_segs.append(current)
                current = []
            else:
                current.append(tok)
        pattern_segs.append(current)
        if len(pattern_segs) != len(path_segs):
            return False
        for pseg, s in zip(pattern_segs, path_segs):
            if not match_segment(pseg, s):
                return False
        return True