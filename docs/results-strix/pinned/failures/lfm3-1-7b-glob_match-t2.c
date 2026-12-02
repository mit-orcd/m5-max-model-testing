#include <string.h>

int glob_match(const char *pat, const char *str) {
    if (!pat || !str) return 0;
    int mlen = strlen(pat);
    int slen = strlen(str);
    
    for (int i = 0; i <= mlen && i < slen; ++i) {
        switch (pat[i]) {
            case '*':
                // * matches any sequence, including empty
                if (i == slen - 1) { // last character is *
                    return str[i+1] == '\0' ? 1 : 0;
                }
                // find next non-* in pat starting from i+1
                int j = i + 1;
                while (j < mlen && pat[j] != '*') ++j;
                // now we can match any sequence of length (slen - j) to str[i...]
                if (strlen(str) - j >= slen - i) {
                    return 1; // * matches everything up to end, but need exact? Actually whole string must match.
                    // Wait: The pattern may have multiple *, we need to handle sequentially.
                }
                break;
            case '?':
                if (i == slen - 1) { // last char is ?
                    return str[i] != '\0' ? 1 : 0; // exactly one character, so must be a single char
                }
                // match exactly one character at position i in str
                if (str[i] == pat[i+1])? No...
        }
    }
}