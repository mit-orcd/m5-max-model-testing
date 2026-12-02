```c
#include <string.h>

int glob_match(const char *pat, const char *str)
{
    size_t plen = strlen(pat);
    size_t slen = strlen(str);
    int prev[slen + 1];
    int curr[slen + 1];

    memset(prev, 0, sizeof(prev));
    memset(curr, 0, sizeof(curr));
    prev[0] = 1;

    for (size_t i = 1; i <= plen; i++) {
        memset(curr, 0, sizeof(curr));
        if (pat[i - 1] == '*') {
            curr[0] = prev[0];
        }
        for (size_t j = 1; j <= slen; j++) {
            if (pat[i - 1] == '*') {
                curr[j] = curr[j - 1] || prev[j];
            } else if (pat[i - 1] == '?') {
                curr[j] = prev[j - 1];
            } else {
                curr[j] = (pat[i - 1] == str[j - 1]) && prev[j - 1];
            }
        }