#include <ctype.h>

void trim(char *s) {
    char *end, *p;

    /* Strip leading whitespace */
    while (isspace((unsigned char)*s))
        s++;

    /* Strip trailing whitespace */
    end = s + strlen(s);
    while (end > s && isspace((unsigned char)*(end - 1)))
        end--;
    *end = '\0';

    /* Shift string left to remove leading whitespace */
    p = s;
    while (*end) {
        *p++ = *s++;
        s++;
        end++;
    }
    *p = '\0';
}