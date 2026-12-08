#include <stddef.h>

int glob_match(const char *pat, const char *str)
{
    /* Skip leading '*' characters */
    while (*pat == '*')
        ++pat;

    /* End of pattern: string must also be at end */
    if (*pat == '\0')
        return *str == '\0';

    /* Match a single character */
    if (*pat == '?')
        return (*str != '\0' && glob_match(pat + 1, str + 1));

    /* Match a sequence of characters */
    if (*pat == '*')
    {
        /* Skip consecutive '*' to avoid redundant recursion */
        while (*pat == '*')
            ++pat;

        /* Try to match the rest of the pattern at each possible
           position in the string, including the current one. */
        while (*str)
        {
            if (glob_match(pat, str))
                return 1;
            ++str;
        }
        /* Also try matching the rest of the pattern with an empty suffix. */
        return glob_match(pat, str);
    }

    /* Literal character match */
    if (*pat == *str)
        return glob_match(pat + 1, str + 1);

    /* No match */
    return 0;
}