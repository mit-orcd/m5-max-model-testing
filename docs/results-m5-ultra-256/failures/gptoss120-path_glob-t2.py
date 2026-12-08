import re
from functools import lru_cache

def _parse_pattern(pat: str):
    """Split pattern into segments, respecting backslash escaping of '/'."""
    segs = []
    cur = []
    i = 0
    L = len(pat)
    while i < L:
        c = pat[i]
        if c == "\\" and i + 1 < L:
            # escaped character – take it literally
            cur.append(pat[i + 1])
            i += 2
        elif c == "/":
            segs.append("".join(cur))
            cur.clear()
            i += 1
        else:
            cur.append(c)
            i += 1
    segs.append("".join(cur))
    return segs


def _segment_to_regex(seg: str) -> re.Pattern:
    """Convert a single glob segment (no unescaped '/') to a compiled regex."""
    i = 0
    out = []
    L = len(seg)
    while i < L:
        ch = seg[i]
        if ch == "*":
            out.append(".*")
            i += 1
        elif ch == "?":
            out.append(".")
            i += 1
        elif ch == "[":
            # find the closing ]
            j = i + 1
            while j < L and seg[j] != "]":
                j += 1
            if j >= L:          # no closing ], treat '[' literally
                out.append(re.escape("["))
                i += 1
                continue
            inner = seg[i + 1 : j]
            if inner and inner[0] == "!":
                inner = "^" + inner[1:]
            out.append("[" + inner + "]")
            i = j + 1
        else:
            out.append(re.escape(ch))
            i += 1
    pattern = "^" + "".join(out) + "$"
    return re.compile(pattern)


def match(pattern: str, path: str) -> bool:
    """Return True iff the glob *pattern* matches the whole *path*."""
    pat_segs = _parse_pattern(pattern)
    path_segs = path.split("/")

    # pre‑compile regexes for non‑** segments
    compiled = [
        None if seg == "**" else _segment_to_regex(seg) for seg in pat_segs
    ]

    @lru_cache(None)
    def _dp(p_i: int, s_i: int) -> bool:
        # reached end of pattern
        if p_i == len(pat_segs):
            return s_i == len(path_segs)

        if pat_segs[p_i] == "**":
            # try to consume 0..remaining segments
            for k in range(s_i, len(path_segs) + 1):
                if _dp(p_i + 1, k):
                    return True
            return False

        # normal segment must match exactly one path segment
        if s_i >= len(path_segs):
            return False
        if compiled[p_i].fullmatch(path_segs[s_i]):
            return _dp(p_i + 1, s_i + 1)
        return False

    return _dp(0, 0)