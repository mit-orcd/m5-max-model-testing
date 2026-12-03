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
                        chars.append((ord(p[j]), ord(p[j + 2])))
                        j += 3
                    else:
                        chars.append((ord(p[j]), ord(p[j])))
                        j += 1
                if j < len(p) and p[j] == ']':
                    tokens.append(('char_class', chars, negate))
                    i = j + 1
                else:
                    tokens.append(('literal', p[i]))
                    i += 1
            elif p[i] == '?':
                tokens.append(('any_char',))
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

    def parse_path(p):
        return p.split('/')

    def match_segment(seg_pattern, seg_path):
        tokens = parse_pattern(seg_pattern)
        n = len(tokens)
        m = len(seg_path)
        dp = [[False] * (m + 1) for _ in range(n + 1)]
        dp[0][0] = True
        for i in range(1, n + 1):
            if tokens[i - 1][0] == 'star':
                dp[i][0] = dp[i - 1][0]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                tok = tokens[i - 1]
                if tok[0] == 'literal':
                    dp[i][j] = dp[i - 1][j - 1] and seg_path[j - 1] == tok[1]
                elif tok[0] == 'any_char':
                    dp[i][j] = dp[i - 1][j - 1]
                elif tok[0] == 'star':
                    dp[i][j] = dp[i - 1][j] or dp[i][j - 1]
                elif tok[0] == 'char_class':
                    chars, negate = tok[1], tok[2]
                    in_class = any(a <= ord(seg_path[j - 1]) <= b for a, b in chars)
                    if negate:
                        in_class = not in_class
                    dp[i][j] = dp[i - 1][j - 1] and in_class
        return dp[n][m]

    def match_path(pattern, path):
        p_tokens = parse_pattern(pattern)
        path_segments = parse_path(path)
        n = len(p_tokens)
        m = len(path_segments)
        dp = [[False] * (m + 1) for _ in range(n + 1)]
        dp[0][0] = True
        for i in range(1, n + 1):
            if p_tokens[i - 1][0] == 'star' and i >= 2 and p_tokens[i - 2][0] == 'slash':
                dp[i][0] = dp[i - 1][0]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                tok = p_tokens[i - 1]
                if tok[0] == 'slash':
                    dp[i][j] = dp[i - 1][j] and (j == 0 or path_segments[j - 1] == '')
                elif tok[0] == 'star':
                    if i >= 2 and p_tokens[i - 2][0] == 'slash':
                        dp[i][j] = dp[i - 1][j] or (dp[i][j - 1] and path_segments[j - 2] == '')
                    else:
                        dp[i][j] = dp[i - 1][j] or dp[i][j - 1]
                else:
                    if tok[0] == 'literal' and tok[1] == '/':
                        dp[i][j] = dp[i - 1][j] and (j == 0 or path_segments[j - 1] == '')
                    else:
                        seg_match = match_segment(tok[1] if tok[0] == 'literal' else tok[0], path_segments[j - 1]) if tok[0] != 'slash' else (j == 0 or path_segments[j - 1] == '')
                        dp[i][j] = dp[i - 1][j - 1] and seg_match
        return dp[n][m]

    return match_path(pattern, path)