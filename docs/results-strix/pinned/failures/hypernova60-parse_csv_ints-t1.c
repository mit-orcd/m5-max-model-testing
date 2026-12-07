#include <stdlib.h>
#include <stddef.h>

int parse_csv_ints(const char *s, int *out, int max)
{
    int count = 0;
    const char *p = s;

    while (count < max && *p != '\0') {
        /* strtol handles optional leading minus and digits */
        int value = (int)strtol(p, &p, 10);
        *out++ = value;
        ++count;

        if (*p == ',')
            ++p;               /* skip the comma */
        else
            break;             /* end of string or malformed input */
    }
    return count;
}