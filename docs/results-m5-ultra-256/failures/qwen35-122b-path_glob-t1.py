import re

def match(pattern, path):
    # Convert glob pattern to regex
    regex = ""
    i = 0
    n = len(pattern)
    
    while i < n:
        c = pattern[i]
        if c == '\\':
            if i + 1 < n:
                regex += re.escape(pattern[i+1])
                i += 2
            else:
                regex += re.escape(c)
                i += 1
        elif c == '*':
            if i + 1 < n and pattern[i+1] == '*':
                # Handle **
                regex += '.*'
                i += 2
            else:
                # Handle single * (matches anything except /)
                regex += '[^/]*'
                i += 1
        elif c == '?':
            # Matches exactly one character, but never /
            regex += '[^/]'
            i += 1
        elif c == '[':
            # Handle character class
            j = i + 1
            if j < n and pattern[j] == '!':
                j += 1
            if j < n and pattern[j] == ']':
                j += 1
            
            while j < n and pattern[j] != ']':
                j += 1
            
            if j == n:
                regex += re.escape(c)
                i += 1
            else:
                char_class = pattern[i+1:j]
                # Escape special regex characters inside class except ^, -, ]
                # But we need to handle ranges and negation carefully
                # Let's reconstruct the class content safely
                class_content = ""
                k = 0
                while k < len(char_class):
                    cc = char_class[k]
                    if cc == '\\' and k + 1 < len(char_class):
                        class_content += re.escape(char_class[k+1])
                        k += 2
                    elif cc == '-' and k > 0 and k < len(char_class) - 1:
                        class_content += cc
                        k += 1
                    elif cc in '.^$+{}|()':
                        class_content += '\\' + cc
                        k += 1
                    else:
                        class_content += cc
                        k += 1
                
                regex += '[' + class_content + ']'
                i = j + 1
        else:
            regex += re.escape(c)
            i += 1
    
    # The whole path must match
    return bool(re.fullmatch(regex, path))