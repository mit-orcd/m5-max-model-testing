import re

def match(pattern, path):
    # Escape regex special characters except our glob tokens
    # We handle escaping manually to support the backslash requirement
    regex_parts = []
    i = 0
    while i < len(pattern):
        char = pattern[i]
        if char == '\\':
            if i + 1 < len(pattern):
                regex_parts.append(re.escape(pattern[i + 1]))
                i += 2
                continue
            else:
                regex_parts.append(re.escape('\\'))
                i += 1
                continue
        elif char == '*':
            # Check if it's a double star '**'
            if i + 1 < len(pattern) and pattern[i + 1] == '*':
                regex_parts.append('.*')
                i += 2
                continue
            else:
                # Single '*' matches zero or more characters except '/'
                regex_parts.append('[^/]*')
                i += 1
        elif char == '?':
            # '?' matches exactly one character except '/'
            regex_parts.append('[^/]')
            i += 1
        elif char == '[':
            # Handle character classes
            j = i + 1
            if j < len(pattern) and pattern[j] == '!':
                negate = True
                j += 1
            else:
                negate = False
            
            class_content = []
            while j < len(pattern) and pattern[j] != ']':
                if j + 2 < len(pattern) and pattern[j] == '\\' and pattern[j+1] != ']':
                    # This is a simplification; usually, inside [], only ] needs escaping
                    class_content.append(pattern[j])
                    j += 1
                elif j + 2 < len(pattern) and j + 1 < len(pattern) and pattern[j+1] == '-' and pattern[j+2] != ']':
                    # Range
                    start = pattern[j]
                    end = pattern[j+2]
                    class_content.append(f'{re.escape(start)}-{re.escape(end)}')
                    j += 3
                    continue
                else:
                    class_content.append(re.escape(pattern[j]))
                    j += 1
            
            if j < len(pattern):
                j += 1 # skip ']'
            
            content = "".join(class_content)
            if negate:
                regex_parts.append(f'[^{content}]')
            else:
                regex_parts.append(f'[{content}]')
            i = j
        elif char == '/':
            regex_parts.append('/')
            i += 1
        else:
            regex_parts.append(re.escape(char))
            i += 1

    # The pattern must match the whole path
    regex_string = '^' + ''.join(regex_parts) + '$'
    try:
        return bool(re.match(regex_string, path))
    except re.error:
        return False