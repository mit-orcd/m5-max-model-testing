```python
def match(pattern, path):
    def parse_pattern(p):
        segments = []
        i = 0
        while i < len(p):
            if p[i] == '\\':
                if i + 1 < len(p):
                    segments.append(('char', p[i+1]))
                    i += 2
                else:
                    segments.append(('char', '\\'))
                    i += 1
            elif p[i:i+2] == '**':
                segments.append(('glob_star', None))
                i += 2
            elif p[i] == '*':
                segments.append(('star', None))
                i += 1
            elif p[i] == '?':
                segments.append(('question', None))
                i += 1
            elif p[i] == '[':
                i += 1
                negate = False
                if i < len(p) and p[i] == '!':
                    negate = True
                    i += 1
                chars = []
                while i < len(p) and p[i] != ']':
                    if i + 2 < len(p) and p[i+1] == '-':
                        start = p[i]
                        end = p[i+2]
                        chars.append(('range', start, end))
                        i += 3
                    else:
                        chars.append(('char', p[i]))
                        i += 1
                if i < len(p): i += 1 # skip ']'
                segments.append(('class', negate, chars))
            else:
                segments.append(('char', p[i]))
                i += 1
        return segments

    def match_class(cls_data, char):
        negate, rules = cls_data
        for rule in rules:
            if rule[0] == 'char':
                if rule[1] == char: return not negate
            elif rule[0] == 'range':
                if rule[1] <= char <= rule[2]: return not negate
        return negate

    def solve(p_idx, s_idx, pattern_segs, path_segs):
        if p_idx == len(pattern_segs):
            return s_idx == len(path_segs)

        seg = pattern_segs[p_idx]

        if seg[0] == 'glob_star':
            # Try matching zero or more segments
            for k in range(s_idx, len(path_segs) + 1):
                if solve(p_idx + 1, k, pattern_segs, path_segs):
                    return True
            return False

        # For non-glob-star, we must match exactly one segment (or part of it)
        # But the problem implies segments are separated by '/'. 
        # Let's refine: if the pattern is 'a/**/b', segments are ['a', '**', 'b'].
        # If the path is 'a/x/y/b', segments are ['a', 'x', 'y', 'b'].
        
        # If we are at a non-glob-star, we need to match the current segment.
        # However, if the next segment is a glob_star, we handle it via recursion.
        
        # Let's handle the logic: if current segment is not glob_star, 
        # it must match exactly one segment in path_segs (unless it's a trailing star).
        # But wait, 'a/b' vs 'a/b/c'. If pattern is 'a/b', it shouldn't match 'a/b/c'.
        # The segments are split by '/'.
        
        # Let's re-evaluate: The pattern is a sequence of tokens.
        # We can split the path into segments by '/'.
        # A pattern like 'a/b' has segments ['a', 'b'].
        # A pattern like 'a/**/b' has segments ['a', '**', 'b'].
        
        # If the current pattern segment is not '**', it must match exactly one path segment.
        # But '*' and '?' match characters within a segment.
        
        # Let's use a different approach: 
        # Split pattern into 'parts' separated by '/'.
        # If a part is '**', it's a special separator.
        pass

    # Re-implementing with a cleaner split-based approach
    def get_parts(p):
        parts = []
        i = 0
        while i < len(p):
            if p[i:i+2] == '**':
                parts.append(('**', None))
                i += 2
            elif p[i] == '/':
                i += 1
            else:
                # Collect segment until '/' or '**'
                seg_tokens = []
                while i < len(p) and p[i:i+2] != '**' and p[i] != '/':
                    if p[i] == '\\':
                        if i + 1 < len(p):
                            seg_tokens.append(('char', p[i+1]))
                            i += 2
                        else:
                            seg_tokens.append(('char', '\\'))
                            i += 1
                    elif p[ covers := p[i] ] == '[':
                        i += 1
                        negate = False
                        if i < len(p) and p[i] == '!':
                            negate = True
                            i += 1
                        rules = []
                        while i < len(p) and p[i] != ']':
                            if i + 2 < len(p) and p[i+1] == '-':
                                rules.append(('range', p[i], p[i+2]))
                                i += 3
                            else:
                                rules.append(('char', p[i]))
                                i += 1
                        if i < len(p): i += 1
                        seg_tokens.append(('class', negate, rules))
                    elif p[i] == '*':
                        seg_tokens.append(('star', None))
                        i += 1
                    elif p[i] == '?':
                        seg_tokens.append(('question', None))
                        i += 1
                    else:
                        seg_tokens.append(('char', p[i]))
                        i += 1
                parts.append(('seg', seg_tokens))
        return parts

    def match_seg(tokens, s):
        # tokens is list of (type, val)
        # s is the string segment
        # This is a classic glob matching problem for a single string
        def backtrack(t_idx, s_idx):
            if t_idx == len(tokens):
                return s_idx == len(s)
            
            token = tokens[t_idx]
            if token[0] == 'star':
                # Try matching zero or more characters
                for k in range(s_idx, len(s) + 1):
                    if backtrack(t_idx + 1, k):
                        return True
                return False
            elif token[0] == 'question':
                if s_idx < len(s):
                    return backtrack(t_idx + 1, s_idx + 1)
                return False
            elif token[0] == 'char':
                if s_idx < len(s) and s[s_idx] == token[1]:
                    return backtrack(t_idx + 1, s_idx + 1)
                return False
            elif token[0] == 'class':
                if s_idx < len(s):
                    negate, rules = token[1], token[2]
                    match = False
                    for r in rules:
                        if r[0] == 'char':
                            if r[1] == s[s_idx]: match = True; break
                        elif r[0] == 'range':
                            if r[1] <= s[s_idx] <= r[2]: match = True; break
                    if match != negate:
                        return backtrack(t_idx + 1, s_idx + 1)
                return False
            return False
        return backtrack(0, 0)

    # The problem is that '**' can match zero or more segments.
    # Let's split pattern into segments and path into segments.
    
    # 1. Parse pattern into a list of components: 'seg_tokens' or '**'
    # 2. Split path by '/' into a list of strings.
    
    # Example: 'a/**/b' -> ['a', '**', 'b']
    # Path 'a/x/y/b' -> ['a', 'x', 'y', 'b']
    
    # We need to handle the case where a pattern segment is empty (e.g., 'a//b')
    # but the problem says '?' and '*' never match '/'.
    # This implies segments are separated by '/'.
    
    # Let's refine the parser to handle the '/' as a delimiter.
    def get_pattern_components(p):
        components = []
        i = 0
        while i < len(p):
            if p[i:i+2] == '**':
                components.append(('glob_star', None))
                i += 2
            elif p[i] == '/':
                i += 1
            else:
                tokens = []
                while i < len(p) and p[i:i+2] != '**' and p[i] != '/':
                    if p[i] == '\\':
                        if i + 1 < len(p):
                            tokens.append(('char', p[i+1]))
                            i += 2
                        else:
                            tokens.append(('char', '\\'))
                            i += 1
                    elif p[i] == '[':
                        i += 1
                        negate = False
                        if i < len(p) and p[i] == '!':
                            negate = True
                            i += 1
                        rules = []
                        while i < len(p) and p[i] != ']':
                            if i + 2 < len(p) and p[i+1] == '-':
                                rules.append(('range', p[i], p[i+2]))
                                i += 3
                            else:
                                rules.append(('char', p[i]))
                                i += 1
                        if i < len(p): i += 1
                        tokens.append(('class', negate, rules))
                    elif p[i] == '*':
                        tokens.append(('star', None))
                        i += 1
                    elif p[i] == '?':
                        tokens.append(('question', None))
                        i += 1
                    else:
                        tokens.append(('char', p[i]))
                        i += 1
                components.append(('seg', tokens))
        return components

    def match_seg_logic(tokens, s):
        memo = {}
        def backtrack(t_idx, s_idx):
            state = (t_idx, s_idx)
            if state in memo: return memo[state]
            if t_idx == len(tokens):
                return s_idx == len(s)
            
            token = tokens[t_idx]
            res = False
            if token[0] == 'star':
                for k in range(s_idx, len(s) + 1):
                    if backtrack(t_idx + 1, k):
                        res = True
                        break
            elif token[0] == 'question':
                if s_idx < len(s):
                    res = backtrack(t_idx + 1, s_idx + 1)
            elif token[0] == 'char':
                if s_idx < len(s) and s[s_idx] == token[1]:
                    res = backtrack(t_idx + 1, s_idx + 1)
            elif token[0] == 'class':
                if s_idx < len(s):
                    negate, rules = token[1], token[2]
                    match = False
                    for r in rules:
                        if r[0] == 'char':
                            if r[1] == s[s_idx]: match = True; break
                        elif r[0] == 'range':
                            if r[1] <= s[s_idx] <= r[2]: match = True; break
                    if match != negate:
                        res = backtrack(t_idx + 1, s_idx + 1)
            memo[state] = res
            return res
        return backtrack(0, 0)

    pattern_comps = get_pattern_components(pattern)
    path_segments = path.split('/')
    
    memo = {}
    def solve(p_idx, s_idx):
        state = (p_idx, s_idx)
        if state in memo: return memo[state]
        
        if p_idx == len(pattern_comps):
            return s_idx == len(path_segments)
        
        comp = pattern_comps[p_idx]
        
        if comp[0] == 'glob_star':
            # Try matching zero or more segments
            for k in range(s_idx, len(path_segments) + 1):
                if solve(p_idx + 1, k):
                    memo[state] = True
                    return True
            memo[state] = False
            return False
        
        # If it's a segment, it must match exactly one path segment
        # unless it's an empty segment (like in 'a//b')
        # But the problem says '*' and '?' don't match '/'.
        # If the pattern is 'a/b', it matches path 'a/b'.
        # If the pattern is 'a/*/b', it matches 'a/x/b'.
        
        # Special case: if the pattern is 'a/' it matches 'a/'.
        # The split('/') on 'a/' gives ['a', ''].
        
        # If the current component is a segment, it matches one path segment.
        # However, if the next component is a glob_star, it's handled.
        # If the current component is a segment, it MUST match exactly one segment.
        
        # One edge case: if the pattern is 'a/**/b' and path is 'a/b', 
        # the segments are ['a', 'b'] and pattern components are ['seg', 'seg', 'glob_star', 'seg'].
        # Wait, 'a/b' split is ['a', 'b']. 'a/**/b' split is ['a', '**', 'b'].
        # If we match 'a' to 'a' and 'b' to 'b', the '**' matches zero segments.
        
        # If the component is a segment, it matches exactly one path segment.
        # But what if the segment is empty (e.g. pattern 'a//b')?
        # The split('/') handles that.
        
s_match = match_seg_logic(comp[1], path_segments[s_idx])
        if s_match:
            if solve(p_idx + 1, s_idx + 1):
                memo[state] = True
                return True
        
        memo[state] = False
        return False

    # The logic above for 'seg' needs to handle the case where the segment 
    # is empty (e.g. pattern 'a//b' -> segments ['a', '', 'b']).
    # If the pattern is 'a/b', it matches 'a/b'.
    # If the pattern is 'a/b/', it matches 'a/b/'.
    
    # Let's re-run the logic:
    # pattern 'a/b' -> components: [('seg', ['a']), ('seg', ['b'])]
    # path 'a/b' -> segments: ['a', 'b']
    # solve(0,0) -> match_seg(['a'], 'a') -> solve(1,1) -> match_seg(['b'], 'b') -> solve(2,2) -> True.
    
    # pattern 'a/**/b' -> [('seg', ['a']), ('glob_star',), ('seg', ['b'])]
    # path 'a/b' -> ['a', 'b']
    # solve(0,0) -> match_seg(['a'], 'a') -> solve(1,1) -> 
    #   solve(1,1) -> glob_star:
    #     k=1: solve(2,1) -> match_seg(['b'], 'b') -> solve(3,2) -> True.
    
    # This looks correct.
    return solve(0, 0)

# The above structure is a bit messy due to the nested function requirements.
# Let's provide a clean, single-function implementation.

def match(pattern, path):
    def get_pattern_components(p):
        components = []
        i = 0
        while i < len(p):
            if p[i:i+2] == '**':
                components.append(('glob_star', None))
                i += 2
            elif p[i] == '/':
                i += 1
            else:
                tokens = []
                while i < len(p) and p[i:i+2] != '**' and p[i] != '/':
                    if p[i] == '\\':
                        if i + 1 < len(p):
                            tokens.append(('char', p[i+1]))
                            i += 2
                        else:
                            tokens.append(('char', '\\'))
                            i += 1
                    elif p[i