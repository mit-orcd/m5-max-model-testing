#include <ctype.h>

void trim(char *s) {
    if (s == NULL || *s == '\0') return;
    
    char *start = s;
    char *end = s + strlen(s) - 1;
    
    // Skip leading whitespace
    while (*start != '\0' && isspace((unsigned char)*start)) {
        start++;
    }
    
    // If string is all whitespace
    if (*start == '\0') {
        *s = '\0';
        return;
    }
    
    // Skip trailing whitespace
    while (end > start && isspace((unsigned char)*end)) {
        end--;
    }
    
    // Move the trimmed string to the beginning
    memmove(s, start, end - start + 1);
    s[end - start + 1] = '\0';
}