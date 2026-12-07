/* glob_match.c - shell style pattern matching */
#include <stddef.h>

/* Forward declaration of the recursive helper */
static int glob_match_helper(const char *pat, const char *str);

/* Public API */
int glob_match(const char *pat, const char *str)
{
    return glob_match_helper(pat, str);
}

/* Recursive matcher */
static int glob_match_helper(const char *pat, const char *str)
{
    /* End of pattern: succeed only if also end of string */
    if (*pat == '\0')
        return (*str == '\0');

    if (*pat == '*') {
        /* Collapse consecutive '*' to a single one */
        while (*pat == '*')
            ++pat;

        /* Try to match the rest of the pattern with the current string,
           or consume one character from the string and try again. */
        if (glob_match_helper(pat, str))
            return 1;
        if (*str && glob_match_helper(pat, str + 1))
            return 1;
        return 0;
    }

    if (*pat == '?') {
        if (!*str)
            return 0;
        return glob_match_helper(pat + 1, str + 1);
    }

    /* Literal character */
    if (!*pat || !*str)
        return 0;
    if (*pat != *str)
        return 0;
    return glob_match_helper(pat + 1, str + 1);
}