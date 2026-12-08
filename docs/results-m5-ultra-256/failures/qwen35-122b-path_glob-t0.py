import re

def match(pattern, path):
    # Convert glob pattern to regex
    regex_parts = []
    i = 0
    n = len(pattern)
    
    while i < n:
        c = pattern[i]
        if c == '\\':
            if i + 1 < n:
                regex_parts.append(re.escape(pattern[i+1]))
                i += 2
            else:
                regex_parts.append(re.escape(c))
                i += 1
        elif c == '*':
            if i + 1 < n and pattern[i+1] == '*':
                # Handle **
                regex_parts.append('(?:[^/]+/)*')
                i += 2
                # Check if followed by / or end
                if i < n and pattern[i] == '/':
                    regex_parts.append('')
                    i += 1
            else:
                # Single * matches zero or more non-slash chars
                regex_parts.append('[^/]*')
                i += 1
        elif c == '?':
            # ? matches exactly one non-slash char
            regex_parts.append('[^/]')
            i += 1
        elif c == '[':
            # Character class
            j = i + 1
            if j < n and pattern[j] == '!':
                j += 1
            if j < n and pattern[j] == ']':
                j += 1
            while j < n and pattern[j] != ']':
                j += 1
            if j >= n:
                # Unclosed bracket, treat as literal
                regex_parts.append(re.escape(c))
                i += 1
            else:
                char_class = pattern[i:j+1]
                # Convert [!...] to [^...]
                if len(char_class) > 1 and char_class[1] == '!':
                    char_class = '[^' + char_class[2:-1] + ']'
                else:
                    char_class = '[' + char_class[1:-1] + ']'
                regex_parts.append(char_class)
                i = j + 1
        else:
            regex_parts.append(re.escape(c))
            i += 1
    
    regex_str = '^' + ''.join(regex_parts) + '$'
    return bool(re.match(regex_str, path))