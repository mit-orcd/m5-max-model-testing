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
                    regex_parts.append('.*')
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
                    # Negated class: match any char except those in class, and not '/'
                    # We need to build a regex character class
                    inner = content[1:]
                    # Convert range a-z to a-z
                    # We must ensure '/' is excluded
                    regex_parts.append(f'[^{inner}/]')
                else:
                    # Normal class: match one of these, but not '/'
                    # If '/' is in the class, it should be ignored per rules
                    inner = content.replace('/', '')
                    regex_parts.append(f'[{inner}]')
                i = j + 1
            else:
                regex_parts.append(re.escape('['))
                i += 1
        else:
            regex_parts.append(re.escape(char))
            i += 1

    # Special handling for the '**' logic to ensure it handles slashes correctly
    # The above loop handles basic conversion. Let's refine the '**' to be more robust.
    # Re-evaluating: the prompt says "A path segment that is exactly '**'".
    # This implies we should split by '/' and handle segments.
    
    # Let's use a different approach: split pattern by '/' and match segments.
    return _match_segments(pattern, path)

def _match_segments(pattern, path):
    # Tokenize pattern into segments, preserving escaped characters
    segments = []
    current = []
    i = 0
    while i < len(pattern):
        if pattern[i] == '\\' and i + 1 < len(pattern):
            current.append(pattern[i+1])
            i += 2
        elif pattern[i] == '/':
            segments.append("".join(current))
            current = []
            i += 1
        else:
            current.append(pattern[i])
            i += 1
    segments.append("".join(current))

    path_segments = path.split('/')
    
    memo = {}

    def solve(p_idx, s_idx):
        state = (p_idx, s_idx)
        if state in memo: return memo[state]
        
        if p_idx == len(segments):
            return s_idx == len(path_segments)
        
        # If current pattern segment is exactly '**'
        if segments[p_idx] == '**':
            # Match 0 or more segments
            # Option 1: match 0 segments and move to next pattern segment
            if solve(p_idx + 1, s_idx):
                memo[state] = True
                return True
            # Option 2: match 1 segment and stay on '**'
            if s_idx < len(path_segments) and solve(p_idx, s_idx + 1):
                memo[state] = True
                return True
            memo[state] = False
            return False
        
        # Match single segment
        if s_idx < len(path_segments):
            if _match_single_segment(segments[p_idx], path_segments[s_idx]):
                if solve(p_idx + 1, s_idx + 1):
                    memo[state] = True
                    return True
        
        memo[state] = False
        return False

    return solve(0, 0)

def _match_single_segment(pattern, text):
    i = 0
    t_idx = 0
    while i < len(pattern):
        if t_idx >= len(text):
            # Only '*' can match empty remaining text
            if i < len(pattern) and pattern[i] == '*':
                i += 1
                continue
            return False
        
        if pattern[i] == '*':
            # Greedy match for '*' within a segment
            # Try all possible lengths for '*'
            for length in range(len(text) - t_idx, -1, -1):
                if _match_single_segment(pattern[i+1:], text[t_idx + length:]):
                    return True
            return False
        elif pattern[i] == '?':
            t_idx += 1
            i += 1
        elif pattern[i] == '[':
            j = i + 1
            while j < len(pattern) and pattern[j] != ']':
                if pattern[j] == '\\': j += 1
                j += 1
            if j >= len(pattern):
                if text[t_idx] == '[':
                    t_idx += 1
                    i += 1
                else: return False
            else:
                content = pattern[i+1:j]
                match_found = False
                if content.startswith('!'):
                    # Negation
                    inner = content[1:]
                    if not _char_in_class(inner, text[t_idx]):
                        match_found = True
                else:
                    if _char_in_class(content, text[t_idx]):
                        match_found = True
                
                if match_found:
                    t_idx += 1
                    i = j + 1
                else:
                    return False
        else:
            if text[t_idx] != pattern[i]:
                return False
            t_idx += 1
            i += 1
            
    return i == len(pattern) and t_idx == len(text)

def _char_in_class(class_str, char):
    i = 0
    while i < len(class_str):
        if i + 2 < len(class_str) and class_str[i+1] == '-':
            start = class_str[i]
            end = class_str[i+2]
            if start <= char <= end:
                return True
            i += 3
        else:
            if class_str[i] == char:
                return True
            i += 1
    return False