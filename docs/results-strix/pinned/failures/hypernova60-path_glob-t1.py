def match(pattern: str, path: str) -> bool:
    # ----------------------------------------------------------------------
    # Parse pattern into a list of segments, handling escaped '/'.
    # ----------------------------------------------------------------------
    segs = []
    cur = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == '\\':
            # Escape next character (including '/' or '[' etc.)
            i += 1
            if i < len(pattern):
                cur.append(pattern[i])
            i += 1
        elif ch == '/':
            segs.append(''.join(cur))
            cur = []
            i += 1
        else:
            cur.append(ch)
            i += 1
    segs.append(''.join(cur))

    # ----------------------------------------------------------------------
    # Split path into components (no escaping needed).
    # ----------------------------------------------------------------------
    path_parts = [p for p in path.split('/') if p != '']

    # ----------------------------------------------------------------------
    # Helper: match a single segment pattern against a path component.
    # ----------------------------------------------------------------------
    def segment_match(pat: str, text: str) -> bool:
        # Convert pattern string into token list.
        tokens = []
        i = 0
        while i < len(pat):
            ch = pat[i]
            if ch == '\\':
                i += 1
                if i < len(pat):
                    tokens.append(('LIT', pat[i]))
                i += 1
            elif ch == '?':
                tokens.append(('Q',))
                i += 1
            elif ch == '*':
                tokens.append(('S',))
                i += 1
            elif ch == '[':
                i += 1
                neg = False
                if i < len(pat) and pat[i] == '!':
                    neg = True
                    i += 1
                chars = set()
                while i < len(pat) and pat[i] != ']':
                    if pat[i] == '\\' and i + 1 < len(pat):
                        i += 1
                        chars.add(pat[i])
                    elif i + 2 < len(pat) and pat[i+1] == '-':
                        # range a-z
                        start = pat[i]
                        end = pat[i+2]
                        for c in range(ord(start), ord(end) + 1):
                            chars.add(chr(c))
                        i += 3
                    else:
                        chars.add(pat[i])
                        i += 1
                # consume closing ']'
                if i < len(pat) and pat[i] == ']':
                    i += 1
                tokens.append(('CLS', neg, chars))
            else:
                tokens.append(('LIT', ch))
                i += 1

        # DP: dp[j] = can match first i tokens to first j chars of text
        dp = [False] * (len(text) + 1)
        dp[0] = True
        for tok in tokens:
            new_dp = [False] * (len(text) + 1)
            if tok[0] == 'LIT':
                lit = tok[1]
                for j in range(len(text) + 1):
                    if j > 0 and dp[j-1] and text[j-1] == lit:
                        new_dp[j] = True
            elif tok[0] == 'Q':
                for j in range(1, len(text) + 1):
                    if dp[j-1]:
                        new_dp[j] = True
            elif tok[0] == 'S':
                # star matches zero or more chars
                # new_dp[j] = dp[j] (match empty) or new_dp[j-1] (consume one)
                for j in range(len(text) + 1):
                    if dp[j]:
                        new_dp[j] = True
                for j in range(1, len(text) + 1):
                    if new_dp[j-1]:
                        new_dp[j] = True
            elif tok[0] == 'CLS':
                neg, set_ = tok[1], tok[2]
                for j in range(1, len(text) + 1):
                    ch = text[j-1]
                    if (ch in set_) ^ neg:
                        if dp[j-1]:
                            new_dp[j] = True
            else:
                # should not happen
                pass
            dp = new_dp
        return dp[len(text)]

    # ----------------------------------------------------------------------
    # Recursive matcher handling '**' segments.
    # ----------------------------------------------------------------------
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def rec(p_idx: int, s_idx: int) -> bool:
        if p_idx == len(segs):
            return s_idx == len(path_parts)
        seg = segs[p_idx]
        if seg == '**':
            # zero segments
            if rec(p_idx + 1, s_idx):
                return True
            # consume one segment and stay on '**'
            if s_idx < len(path_parts) and rec(p_idx, s_idx + 1):
                return True
            return False
        else:
            if s_idx >= len(path_parts):
                return False
            if segment_match(seg, path_parts[s_idx]):
                return rec(p_idx + 1, s_idx + 1)
            return False

    return rec(0, 0)