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
                // For simplicity, we can just set a flag that remaining part must match anywhere in str starting at current position.
                // Let's implement standard algorithm: iterate over pat with pointer p, over str with q.
                // We'll rewrite using two pointers approach later. Here we continue simple loop but need to handle * correctly.
                // Instead of complex handling here, let's use a simpler method:
                // Since C11 doesn't have regex, we can implement naive matching: iterate through pat and str char by char with wildcards.
                // But easier: treat '*' as skipping any number of characters in str. We'll handle after scanning non-* chars.
                // Let's restructure: first find positions where pat has non-* characters; they must match exactly in str at corresponding positions, while * can consume zero or more chars between them.
                // This is classic glob matching with '*' as wildcard for any sequence. We'll implement using two indices i (pat) and j (str).
                // However we already have a loop over pat index; let's restructure entire function properly.
                break;
            case '?':
                // matches exactly one character
                if (i == slen - 1 && str[i] != pat[i]) return 0;
                ++i; // move past this char in pat, but also consume one char from str? Actually we need to advance both pointers appropriately.
                break;
            case 'a'..'z'..'Z'..'A'..'9'..'.'..'^' etc: literal match
            default:
                if (pat[i] != str[j]) return 0;
                ++i; ++j;
        }
    }
    // This approach is messy. Let's implement a straightforward two-pointer scan.
}