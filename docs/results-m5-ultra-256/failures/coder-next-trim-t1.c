#include <ctype.h>

void trim(char *s) {
    if (s == NULL || *s == '\0') return;
    
    char *start = s;
    char *end = s;
    
    // Skip leading whitespace
    while (*start && isspace((unsigned char)*start)) {
        start++;
    }
    
    // If string is all whitespace
    if (*start == '\0') {
        *s = '\0';
        return;
    }
    
    // Find end of non-whitespace content
    while (*end) {
        end++;
    }
    end--; // Point to last character
    
    // Skip trailing whitespace
    while (end > start && isspace((unsigned char)*end)) {
        end--;
    }
    
    // Move trimmed string to the beginning
    size_t len = end - start + 1;
    memmove(s, start, len);
    s[len] = '\0';
}