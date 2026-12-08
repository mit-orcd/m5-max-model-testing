def match(pattern, path):
    def parse_class(p, i):
        # p[i] == '['
        i += 1
        neg = False
        if i < len(p) and p[i] == '!':
            neg = True
            i += 1
        chars = []
        while i < len(p) and p[i] != ']':
            c = p[i]
            i += 1
            if c == '\\' and i < len(p):
                chars.append(p[i])
                i += 1
                continue
            if not neg and i < len(p) and p[i] == '-' and p[i+1] != ']':
                start = chars.pop()
                end = p[i+1]
                i += 2
                for code in range(ord(start), ord(end) + 1):
                    chars.append(chr(code))
            else:
                chars.append(c)
        if i < len(p):
            i += 1  # skip ']'
        return set(chars), neg, i

    def tokenize(p):
        tokens = []
        i = 0
        while i < len(p):
            c = p[i]
            if c == '\\' and i + 1 < len(p):
                tokens.append(('lit', p[i+1]))
                i += 2
            elif c == '[':
                chars, neg, i = parse_class(p, i)
                tokens.append(('class', chars, neg))
            elif c == '?':
                tokens.append(('q',))
                i += 1
            elif c == '*':
                tokens.append(('star',))
                i += 1
            else:
                tokens.append(('lit', c))
                i += 1
        return tokens

    def match_segment(seg, tokens):
        n = len(tokens)
        m = len(seg)
        dp = [[False] * (m + 1) for _ in range(n + 1)]
        dp[0][0] = True
        for i in range(n):
            typ = tokens[i][0]
            for j in range(m + 1):
                if not dp[i][j]:
                    continue
                if typ == 'lit':
                    if j < m and seg[j] == tokens[i][1]:
                        dp[i+1][j+1] = True
                elif typ == 'q':
                    if j < m and seg[j] != '/':
                        dp[i+1][j+1] = True
                elif typ == 'star':
                    dp[i+1][j] = True
                    if j < m and seg[j] != '/':
                        dp[i+1][j+1] = True
                elif typ == 'class':
                    if j < m and seg[j] != '/':
                        chars, neg = tokens[i][1], tokens[i][2]
                        ok = (seg[j] in chars) if not neg else (seg[j] not in chars)
                        if ok:
                            dp[i+1][j+1] = True
        return dp[n][m]

    pat_segs = pattern.split('/')
    path_segs = path.split('/')
    n_pat = len(pat_segs)
    n_path = len(path_segs)

    pat_tokens = [tokenize(s) for s in pat_segs]

    # dp[i][j] = first i pattern segments match first j path segments
    dp = [[False] * (n_path + 1) for _ in range(n_pat + 1)]
    dp[0][0] = True

    for i in range(n_pat):
        for j in range(n_path + 1):
            if not dp[i][j]:
                continue
            if pat_segs[i] == '**':
                # match zero or more whole segments
                dp[i+1][j] = True
                for k in range(j, n_path):
                    if match_segment(path_segs[k], pat_tokens[i]):
                        dp[i+1][k+1] = True
                    else:
                        break
            else:
                if j < n_path and match_segment(path_segs[j], pat_tokens[i]):
                    dp[i+1][j+1] = True

    return dp[n_pat][n_path]