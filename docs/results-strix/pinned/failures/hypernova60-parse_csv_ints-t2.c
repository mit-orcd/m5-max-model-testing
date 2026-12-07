#include <stdlib.h>

int parse_csv_ints(const char *s, int *out, int max)
{
    int count = 0;
    const char *p = s;

    while (count < max && *p != '\0') {
        /* strtol parses the integer and stops at the first non‑digit character */
        int value = (int)strtol(p, &p, 10);

        *out = value;
        ++out;
        ++count;

        if (*p == ',')
            ++p;               /* skip the comma and continue */
        else
            break;             /* reached end of string or malformed input */
    }
    return count;
}