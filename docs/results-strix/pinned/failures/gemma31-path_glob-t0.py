import re

def match(pattern, path):
    # Escape regex special characters except our glob tokens
    # We handle the glob tokens manually to convert them to regex
    regex_parts = []
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == '\\':
            if i + 1 < len(pattern):
                regex_parts.append(re.escape(pattern[i + 1]))
                i += 2
            else:
                regex_parts.append(re.escape('\\'))
                i += 1
        elif char == '*':
            if i + 1 < len(pattern) and pattern[i + 1] == '*':
                # Check if it's exactly '**' as a segment or part of one
                # The prompt says "A path segment that is exactly '**'"
                # but usually ** matches across directories.
                # To implement "segment that is exactly '**'", we check boundaries.
                is_start = (i == 0 or pattern[i-1] == '/')
                is_end = (i + 2 == len(pattern) or pattern[i+2] == '/')
                if is_start and is_end:
                    regex_parts.append('(?:/(?:[^/]*)(?:/|$))*')
                    i += 2
                else:
                    regex_parts.append('[^/]*')
                    i += 1
            else:
                regex_parts.append('[^/]*')
                i += 1
        elif char == '?':
            regex_parts.append('[^/]')
            i += 1
        elif char == '[':
            # Find closing bracket
            j = i + 1
            while j < len(pattern) and pattern[j] != ']':
                if pattern[j] == '\\':
                    j += 1
                j += 1
            if j < len(pattern):
                content = pattern[i+1:j]
                # Handle negation [!]
                if content.startswith('!'):
                    # Negated class: everything except these chars, but still not '/'
                    # We use a lookahead or a subtraction logic
                    # Simplest: [^/&&[^...]] -> not possible in standard re
                    # We'll build a character class that excludes / and the specified chars
                    inner = content[1:]
                    # Convert range a-z to regex range
                    # This is a simplification; a robust parser would be needed for complex ranges
                    # But for standard glob:
                    res = ""
                    k = 0
                    while k < len(inner):
                        if k + 2 < len(inner) and inner[k+1] == '-':
                            res += re.escape(inner[k]) + '-' + re.escape(inner[k+2])
                            k += 3
                        else:
                            res += re.escape(inner[k])
                            k += 1
                    regex_parts.append(f'[^/{res}]')
                else:
                    res = ""
                    k = 0
                    while k < len(content):
                        if k + 2 < len(content) and content[k+1] == '-':
                            res += re.escape(content[k]) + '-' + re.escape(content[k+2])
                            k += 3
                        else:
                            res += re.escape(content[k])
                            k += 1
                    regex_parts.append(f'[{res}]')
                i = j + 1
            else:
                regex_parts.append(re.escape('['))
                i += 1
        else:
            regex_parts.append(re.escape(char))
            i += 1

    # Special handling for the '**' logic to ensure it doesn't double slash
    # and matches the whole path.
    pattern_str = "".join(regex_parts)
    
    # The '**' logic above might create double slashes or leading slashes.
    # We normalize the regex to handle the path boundaries.
    # Since we used (?:/(?:[^/]*)(?:/|$))*, we need to be careful.
    
    # To strictly follow "A path segment that is exactly '**'", 
    # we should treat the path as a list of segments.
    
    # Let's refine: if pattern is 'a/**/b', it matches 'a/b', 'a/x/b', 'a/x/y/b'
    # The regex approach is tricky with the "exactly **" rule.
    # Let's use a simpler approach: replace '**' with a regex that matches 0 or more segments.
    
    # Re-evaluating the regex construction for '**'
    # If we see '**' and it's a full segment, it's (?:/[^/]*)?
    
    # Let's use a more robust replacement for the specific '**' segment rule:
    # 1. Split pattern by '/'
    # 2. For each segment, if segment == '**', it's (?:/[^/]*)*
    # 3. Otherwise, convert segment to regex (handling ?, [], etc)
    # 4. Join with /
    
    # However, the prompt says "A path segment that is exactly '**'".
    # This implies we should split by '/'.
    
    def segment_to_regex(seg):
        res = ""
        k = 0
        while k < len(seg):
            c = seg[k]
            if c == '\\':
                if k + 1 < len(seg):
                    res += re.escape(seg[k+1])
                    k += 2
                else:
                    res += re.escape('\\')
                    k += 1
            elif c == '*':
                res += '[^/]*'
                k += 1
            elif c == '?':
                res += '[^/]'
                k += 1
            elif c == '[':
                j = k + 1
                while j < len(seg) and seg[j] != ']':
                    if seg[j] == '\\': j += 1
                    j += 1
                if j < len(seg):
                    content = seg[k+1:j]
                    if content.startswith('!'):
                        inner = content[1:]
                        # Range expansion
                        r = ""
                        m = 0
                        while m < len(inner):
                            if m + 2 < len(inner) and inner[m+1] == '-':
                                r += re.escape(inner[m]) + '-' + re.escape(inner[m+2])
                                m += 3
                            else:
                                r += re.escape(inner[m])
                                m += 1
                        res += f'[^/{r}]'
                    else:
                        r = ""
                        m = 0
                        while m < len(content):
                            if m + 2 < len(content) and content[m+1] == '-':
                                r += re.escape(content[m]) + '-' + re.escape(content[m+2])
                                m += 3
                            else:
                                r += re.escape(content[m])
                                m += 1
                        res += f'[{r}]'
                    k = j + 1
                else:
                    res += re.escape('[')
                    k += 1
            else:
                res += re.escape(c)
                k += 1
        return res

    # Split pattern by / but respect escapes
    segments = []
    current = []
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\' and i + 1 < len(pattern):
            current.append(pattern[i:i+2])
            i += 2
        elif pattern[i] == '/':
            segments.append("".join(current))
            current = []
            i += 1
        else:
            current.append(pattern[i])
            i += 1
    segments.append("".join(current))

    regex_segments = []
    for seg in segments:
        if seg == '**':
            regex_segments.append('(?:/[^/]*)?')
        else:
            regex_segments.append(segment_to_regex(seg))

    # Join segments. If we have '**', it already includes a leading slash.
    # This is complex. Let's use a simpler join:
    # We'll build the regex by iterating through segments.
    final_regex = ""
    for i, seg in enumerate(segments):
        if seg == '**':
            # Match zero or more segments: /seg1/seg2...
            # If it's the only segment, it matches everything.
            # If it's in the middle, it matches /...
            final_regex += '(?:/[^/]*)*'
        else:
            if i > 0:
                final_regex += '/'
            final_regex += segment_to_regex(seg)
    
    # Special case: if pattern starts with **, it might match leading /
    # But the prompt says paths are separated by '/', usually implying relative paths.
    # We ensure the whole path matches.
    try:
        return re.fullmatch(final_regex, path) is not None
    except:
        return False