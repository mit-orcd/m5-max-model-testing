import functools
import re

def match(pattern: str, path: str) -> bool:
    # ---------- parse pattern into segments ----------
    def split_pattern(pat: str):
        segs = []
        cur = []
        i = 0
        while i < len(pat):
            c = pat[i]
            if c == '\\':                     # escape next char
                if i + 1 < len(pat):
                    cur.append(pat[i + 1])
                    i += 2
                else:
                    cur.append('\\')
                    i += 1
            elif c == '/':                    # separator (if not escaped)
                segs.append(''.join(cur))
                cur = []
                i += 1
            else:
                cur.append(c)
                i += 1
        segs.append(''.join(cur))
        return segs

    pat_segs = split_pattern(pattern)
    path_segs = path.split('/') if path else ['']

    # ---------- compile a segment pattern into tokens ----------
    # token types: ('LIT', char), ('ANY',), ('STAR',), ('CLASS', set, negated)
    def compile_seg(seg: str):
        tokens = []
        i = 0
        while i < len(seg):
            c = seg[i]
            if c == '\\':                     # escaped literal
                if i + 1 < len(seg):
                    tokens.append(('LIT', seg[i + 1]))
                    i += 2
                else:
                    tokens.append(('LIT', '\\'))
                    i += 1
            elif c == '?':
                tokens.append(('ANY',))
                i += 1
            elif c == '*':
                tokens.append(('STAR',))
                i += 1
            elif c == '[':                    # character class
                j = i + 1
                neg = False
                if j < len(seg) and seg[j] == '!':
                    neg = True
                    j += 1
                chars = set()
                while j < len(seg) and seg[j] != ']':
                    if seg[j] == '\\' and j + 1 < len(seg):
                        chars.add(seg[j + 1])
                        j += 2
                    elif (j + 2 < len(seg) and seg[j + 1] == '-' and seg[j + 2] != ']'):
                        start, end = seg[j], seg[j + 2]
                        for code in range(ord(start), ord(end) + 1):
                            chars.add(chr(code))
                        j += 3
                    else:
                        chars.add(seg[j])
                        j += 1
                # if no closing ']', treat '[' literally
                if j >= len(seg) or seg[j] != ']':
                    tokens.append(('LIT', '['))
                    i = i + 1
                else:
                    tokens.append(('CLASS', frozenset(chars), neg))
                    i = j + 1
            else:
                tokens.append(('LIT', c))
                i += 1
        return tokens

    compiled = [compile_seg(s) if s != '**' else '**' for s in pat_segs]

    # ---------- match a single segment ----------
    def match_seg(tokens, text):
        @functools.lru_cache(None)
        def dp(p, t):
            if p == len(tokens):
                return t == len(text)
            typ = tokens[p][0]
            if typ == 'LIT':
                if t < len(text) and text[t] == tokens[p][1]:
                    return dp(p + 1, t + 1)
                return False
            if typ == 'ANY':
                if t < len(text):
                    return dp(p + 1, t + 1)
                return False
            if typ == 'STAR':
                # try to consume 0..remaining chars
                if dp(p + 1, t):
                    return True
                if t < len(text) and dp(p, t + 1):
                    return True
                return False
            if typ == 'CLASS':
                if t < len(text):
                    ch = text[t]
                    in_set = ch in tokens[p][1]
                    if tokens[p][2]:   # negated
                        in_set = not in_set
                    if in_set:
                        return dp(p + 1, t + 1)
                return False
            return False
        return dp(0, 0)

    # ---------- match list of segments ----------
    @functools.lru_cache(None)
    def match_segs(i, j):
        if i == len(compiled) and j == len(path_segs):
            return True
        if i == len(compiled):
            return False
        if compiled[i] == '**':
            # zero segments
            if match_segs(i + 1, j):
                return True
            # one or more segments
            if j < len(path_segs) and match_segs(i, j + 1):
                return True
            return False
        else:
            if j >= len(path_segs):
                return False
            if match_seg(compiled[i], path_segs[j]):
                return match_segs(i + 1, j + 1)
            return False

    return match_segs(0, 0)