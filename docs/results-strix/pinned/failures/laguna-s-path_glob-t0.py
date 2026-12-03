def match(pattern, path):
    def parse_pattern(pat):
        tokens = []
        i = 0
        n = len(pat)
        while i < n:
            c = pat[i]
            if c == '\\':
                if i + 1 < n:
                    tokens.append(('literal', pat[i+1]))
                    i += 2
                else:
                    tokens.append(('literal', '\\'))
                    i += 1
            elif c == '?':
                tokens.append(('anychar', None))
                i += 1
            elif c == '*':
                if i + 1 < n and pat[i+1] == '*':
                    if i + 2 < n and pat[i+2] == '/':
                        tokens.append(('double_star', None))
                        i += 3
                    else:
                        tokens.append(('star', None))
                        i += 1
                else:
                    tokens.append(('star', None))
                    i += 1
            elif c == '[':
                j = i + 1
                negate = False
                if j < n and pat[j] == '!':
                    negate = True
                    j += 1
                chars = set()
                ranges = []
                while j < n and pat[j] != ']':
                    if j + 2 < n and pat[j+1] == '-' and pat[j+2] != ']':
                        ranges.append((pat[j], pat[j+2]))
                        j += 3
                    else:
                        chars.add(pat[j])
                        j += 1
                if j < n and pat[j] == ']':
                    j += 1
                tokens.append(('charclass', (chars, ranges, negate)))
                i = j
            elif c == '/':
                tokens.append(('slash', None))
                i += 1
            else:
                tokens.append(('literal', c))
                i += 1
        return tokens

    def match_tokens(tokens, path):
        if not tokens:
            return path == ''
        if not path:
            return all(t[0] == 'double_star' for t in tokens)
        token = tokens[0]
        rest = tokens[1:]
        if token[0] == 'literal':
            if path[0] == token[1]:
                return match_tokens(rest, path[1:])
            return False
        elif token[0] == 'anychar':
            if path[0] != '/':
                return match_tokens(rest, path[1:])
            return False
        elif token[0] == 'star':
            if path[0] == '/':
                return match_tokens(rest, path)
            return match_tokens(tokens, path[1:]) or match_tokens(rest, path[1:])
        elif token[0] == 'double_star':
            if path[0] == '/':
                return match_tokens(rest, path) or match_tokens(tokens, path[1:])
            return match_tokens(tokens, path[1:]) or match_tokens(rest, path)
        elif token[0] == 'charclass':
            chars, ranges, negate = token[1]
            if path[0] == '/':
                return False
            matched = path[0] in chars
            for lo, hi in ranges:
                if lo <= path[0] <= hi:
                    matched = True
                    break
            if negate:
                matched = not matched
            if matched:
                return match_tokens(rest, path[1:])
            return False
        elif token[0] == 'slash':
            if path[0] == '/':
                return match_tokens(rest, path[1:])
            return False
        return False

    tokens = parse_pattern(pattern)
    return match_tokens(tokens, path)