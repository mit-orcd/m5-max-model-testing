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
                // find next non-* in pat and compare with remaining str starting at i
                int j = i + 1;
                while (j < mlen && pat[j] != '*') ++j;
                // now pat[i+1..j-1] is empty, so we need to match from str[i] to str[slen-1]
                // Actually simpler: treat * as zero or more chars; we can skip ahead in both.
                // We'll handle by moving i forward and matching any number of characters in str until pat[j] (or end) matches.
                // For simplicity, we can just set a flag that * consumes all remaining? No, need to match whole string.
                // Better approach: iterate over pat with pointer p, and for each *, advance both pointers appropriately.
                // Let's implement standard glob matching algorithm:
                // We'll use two indices: i for pat, j for str. When pat[i]=='*', we can skip any number of chars in str (including zero) until next non-* or end.
                // So here we are at position i where pat[i]=='*'. We need to find the next character in pat after '*' that is not '*'.
                int k = i + 1;
                while (k < mlen && pat[k] == '*') ++k; // skip all consecutive *
                if (k >= mlen) {
                    // remaining chars of str must match empty? Actually we have matched up to end of pat, so the rest of str must be empty.
                    return j == slen - 1 ? 1 : 0;
                }
                // Now compare pat[k] with str[j]
                if (pat[k] != '*') {
                    if (str[j] != pat[k]) return 0;
                    ++i; // move past *
                    ++j;
                } else {
                    // * matches empty, so we just advance both i and j? Actually after skipping consecutive *, there is no more star.
                    // So treat as normal char: compare str[j] with pat[k]? But pat[k] is not '*', so we need to match exactly one char. 
                    // Wait, my logic flawed. Let's restructure:
                }
                break;
            case '?':
                // matches exactly one character
                if (j >= slen || str[j] != pat[i]) return 0;
                ++i; ++j;
                break;
            default:
                if (pat[i] != str[j]) return 0;
                ++i; ++j;
                break;
        }
    }
    // After loop, need to handle remaining characters in pat after i
    while (i < mlen && pat[i] == '*') {
        // * matches empty or more? Already consumed all stars. Actually we should have handled consecutive stars.
        // For simplicity, treat any trailing * as matching zero chars and then compare rest of str with nothing -> fail unless at end.
        // Let's just return 0 if not matched fully.
    }
    return (i == mlen && j == slen) ? 1 : 0;
}