def match(pattern, path):
    def parse_class(pat, i):
        if i >= len(pat) or pat[i] != '[':
            return None
        j = i + 1
        negate = False
        if j < len(pat) and pat[j] == '!':
            negate = True
            j += 1
        if j < len(pat) and pat[j] == ']':
            j += 1
        while j < len(pat) and pat[j] != ']':
            j += 1
        if j >= len(pat):
            return None
        inner = pat[i + 1:j]
        if inner.startswith('!'):
            inner = inner[1:]
        return (inner, negate, j + 1)

    def compile_segment(seg):
        tokens = []
        i = 0
        n = len(seg)
        while i < n:
            c = seg[i]
            if c == '\\':
                if i + 1 < n:
                    tokens.append(('lit', seg[i + 1]))
                    i += 2
                else:
                    tokens.append(('lit', '\\'))
                    i += 1
            elif c == '?':
                tokens.append(('q',))
                i += 1
            elif c == '[':
                parsed = parse_class(seg, i)
                if parsed is None:
                    tokens.append(('lit', '['))
                    i += 1
                else:
                    inner, negate, nxt = parsed
                    tokens.append(('class', inner, negate))
                    i = nxt
            else:
                tokens.append(('lit', c))
                i += 1
        return tokens

    def match_segment(tokens, s):
        m = len(tokens)
        n = len(s)
        dp = [[False] * (n + 1) for _ in range(m + 1)]
        dp[0][0] = True
        for i in range(1, m + 1):
            tok = tokens[i - 1]
            if tok[0] == 'lit':
                for j in range(1, n + 1):
                    if dp[i - 1][j - 1] and s[j - 1] == tok[1]:
                        dp[i][j] = True
            elif tok[0] == 'q':
                for j in range(1, n + 1):
                    if dp[i - 1][j - 1]:
                        dp[i][j] = True
            elif tok[0] == 'class':
                inner, negate = tok[1], tok[2]
                for j in range(1, n + 1):
                    if not dp[i - 1][j - 1]:
                        continue
                    ch = s[j - 1]
                    ok = False
                    k = 0
                    L = len(inner)
                    while k < L:
                        c = inner[k]
                        if k + 2 < L and inner[k + 1] == '-' and inner[k + 2] != ']':
                            if ord(c) <= ord(ch) <= ord(inner[k + 2]):
                                ok = True
                                break
                            k += 3
                        else:
                            if c == ch:
                                ok = True
                                break
                            k += 1
                    if negate:
                        ok = not ok
                    if ok:
                        dp[i][j] = True
        return dp[m][n]

    pat_segs = pattern.split('/')
    path_segs = path.split('/')

    from functools import lru_cache

    @lru_cache(maxsize=None)
    def rec(pi, pj):
        if pi == len(pat_segs):
            return pj == len(path_segs)
        seg = pat_segs[pi]
        if seg == '**':
            if rec(pi + 1, pj):
                return True
            for k in range(pj, len(path_segs)):
                if rec(pi + 1, k + 1):
                    return True
            return False
        if pj >= len(path_segs):
            return False
        tokens = compile_segment(seg)
        if match_segment(tokens, path_segs[pj]):
            return rec(pi + 1, pj + 1)
        return False

    return rec(0, 0)