def match(pattern: str, path: str) -> bool:
    # ---------- split pattern into segments (handling escaped '/')
    segs = []
    cur = ''
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == '\\':
            if i + 1 < len(pattern):
                cur += pattern[i + 1]
                i += 2
            else:
                cur += '\\'
                i += 1
        elif ch == '/':
            segs.append(cur)
            cur = ''
            i += 1
        else:
            cur += ch
            i += 1
    segs.append(cur)

    # ---------- split path (no escaping needed)
    path_parts = path.split('/') if path else ['']

    # ---------- tokenise a pattern segment (literal, ?, *, char class)
    def parse_segment(seg: str):
        tokens = []
        i = 0
        while i < len(seg):
            ch = seg[i]
            if ch == '\\':
                if i + 1 < len(seg):
                    tokens.append(('lit', seg[i + 1]))
                    i += 2
                else:
                    tokens.append(('lit', '\\'))
                    i += 1
            elif ch == '*':
                tokens.append(('star',))
                i += 1
            elif ch == '?':
                tokens.append(('q',))
                i += 1
            elif ch == '[':
                j = i + 1
                neg = False
                if j < len(seg) and seg[j] == '!':
                    neg = True
                    j += 1
                chars = []
                while j < len(seg) and seg[j] != ']':
                    if seg[j] == '\\' and j + 1 < len(seg):
                        chars.append(seg[j + 1])
                        j += 2
                    else:
                        chars.append(seg[j])
                        j += 1
                if j >= len(seg):          # no closing ]
                    tokens.append(('lit', '['))
                    i += 1
                    continue
                # build set of characters, handling ranges a-z
                set_ = set()
                raw = ''.join(chars)
                k = 0
                while k < len(raw):
                    if k + 2 < len(raw) and raw[k + 1] == '-':
                        start = raw[k]
                        end = raw[k + 2]
                        for c in range(ord(start), ord(end) + 1):
                            set_.add(chr(c))
                        k += 3
                    else:
                        set_.add(raw[k])
                        k += 1
                tokens.append(('class', set_, not neg))
                i = j + 1
            else:
                tokens.append(('lit', ch))
                i += 1
        return tokens

    # ---------- match a token list against a component string
    def match_tokens(tokens, text):
        from functools import lru_cache

        @lru_cache(None)
        def rec(ti, si):
            if ti == len(tokens):
                return si == len(text)
            typ = tokens[ti][0]
            if typ == 'star':
                # try all possible lengths
                for k in range(si, len(text) + 1):
                    if rec(ti + 1, k):
                        return True
                return False
            if typ == 'q':
                return si < len(text) and rec(ti + 1, si + 1)
            if typ == 'lit':
                return si < len(text) and text[si] == tokens[ti][1] and rec(ti + 1, si + 1)
            if typ == 'class':
                allowed = tokens[ti][2]
                if si < len(text):
                    ch = text[si]
                    if (ch in tokens[ti][1]) == allowed:
                        return rec(ti + 1, si + 1)
                return False
            return False

        return rec(0, 0)

    # ---------- memoise tokenisation of each segment
    seg_token_cache = {}

    # ---------- DP for whole pattern with '**' handling
    from functools import lru_cache

    @lru_cache(None)
    def dp(si, pi):
        if si == len(segs):
            return pi == len(path_parts)
        seg = segs[si]
        if seg == '**':
            # zero segments
            if dp(si + 1, pi):
                return True
            # consume one segment
            if pi < len(path_parts):
                return dp(si, pi + 1)
            return False
        # normal segment: must match exactly one component
        if pi >= len(path_parts):
            return False
        tokens = seg_token_cache.get(seg)
        if tokens is None:
            tokens = parse_segment(seg)
            seg_token_cache[seg] = tokens
        return dp(si + 1, pi + 1) if match_tokens(tokens, path_parts[pi]) else False

    return dp(0, 0)