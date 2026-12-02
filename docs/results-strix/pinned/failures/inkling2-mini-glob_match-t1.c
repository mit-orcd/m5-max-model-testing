```c
#include <string.h>

int glob_match(const char *pat, const char *str)
{
    size_t plen = strlen(pat);
    size_t slen = strlen(str);
    int prev[slen + 1];
    int curr[slen + 1];

    memset(prev, 0, sizeof(prev));
    prev[0] = 1;

    for (size_t i = 1; i <= plen;