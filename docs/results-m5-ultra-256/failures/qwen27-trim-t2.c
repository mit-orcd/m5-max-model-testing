#include <ctype.h>

void trim(char *s)
{
    if (s == NULL)
        return;

    /* Strip leading whitespace */
    while (*s != '\0' && (isspace((unsigned char)*s)))
        s++;

    /* Strip trailing whitespace */
    char *end = s + __builtin_strlen(s);
    while (end > s && isspace((unsigned char)*(end - 1)))
        end--;

    *end = '\0';
}