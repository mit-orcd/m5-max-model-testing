def match(pattern, path):
    def parse_pattern(p):
        tokens = []
        i = 0
        while i < len(p):
            if p[i] == '\\' and i + 1 < len(p):
                tokens.append(('literal', p[i + 1]))
                i += 2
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
                tokens.append(('class', chars, negate))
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

    def parse_path(p):
        return p.split('/')

    def match_segment(tokens, seg):
        if not tokens:
            return seg == ''
        token = tokens[0]
        rest = tokens[1:]
        if token[0] == 'literal':
            return seg.startswith(token[1]) and match_segment(rest, seg[len(token[1]):])
        elif token[0] == 'question':
            return len(seg) > 0 and seg[0] != '/' and match_segment(rest, seg[1:])
        elif token[0] == 'star':
            return match_segment(rest, seg) or (len(seg) > 0 and seg[0] != '/' and match_segment(tokens, seg[1:]))
        elif token[0] == 'class':
            chars, negate = token[1], token[2]
            if seg:
                c = seg[0]
                matched = any(a <= c <= b for a, b in chars)
                if negate:
                    matched = not matched
                return matched and match_segment(rest, seg[1:])
            return False
        elif token[0] == 'slash':
            return seg == '' and match_segment(rest, seg)
        return False

    def match_pattern(tokens, segments, idx):
        if idx == len(segments):
            return not tokens or (len(tokens) == 1 and tokens[0][0] == 'star')
        seg = segments[idx]
        if not tokens:
            return False
        token = tokens[0]
        rest = tokens[1:]
        if token[0] == 'literal':
            return seg.startswith(token[1]) and match_pattern(rest, segments, idx)
        elif token[0] == 'question':
            return len(seg) > 0 and seg[0] != '/' and match_pattern(rest, segments, idx + 1)
        elif token[0] == 'star':
            return match_pattern(rest, segments, idx) or (len(seg) > 0 and seg[0] != '/' and match_pattern(tokens, segments, idx))
        elif token[0] == 'class':
            chars, negate = token[1], token[2]
            if seg:
                c = seg[0]
                matched = any(a <= c <= b for a, b in chars)
                if negate:
                    matched = not matched
                return matched and match_pattern(rest, segments, idx + 1)
            return False
        elif token[0] == 'slash':
            return seg == '' and match_pattern(rest, segments, idx)
        return False

    def process_pattern(tokens):
        processed = []
        i = 0
        while i < len(tokens):
            if tokens[i][0] == 'star' and i + 1 < len(tokens) and tokens[i + 1][0] == 'slash':
                processed.append(('double_star',))
                i += 2
            else:
                processed.append(tokens[i])
                i += 1
        return processed

    tokens = parse_pattern(pattern)
    segments = parse_path(path)
    tokens = process_pattern(tokens)
    return match_pattern(tokens, segments, 0)