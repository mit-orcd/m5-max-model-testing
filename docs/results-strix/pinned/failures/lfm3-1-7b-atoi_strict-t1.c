#include <stdlib.h>
#include <string.h>

int atoi_strict(const char *s, int *out) {
    if (s == NULL || *s == '\0') return 0;
    
    char *end = NULL;
    long val = strtol(s, &end, 10);
    
    if (end != s + strlen(s)) { // trailing characters found
        free(end);
        return -1;
    }
    
    *out = (int)val;
    return 0;
}