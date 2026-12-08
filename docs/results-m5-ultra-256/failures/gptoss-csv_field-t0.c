```c
#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap)
{
    int field = 0;                 /* current field index */
    const char *p = line;          /* pointer to current position in line */
    size_t out_pos = 0;            /* position in output buffer */
    size_t out_len = 0;            /* unescaped length of the field */

    while (1) {
        /* End of line: possible empty field at the end */
        if (*p == '\0') {
            if (field == idx) {    /* empty field at the end */
                if (cap > 0) out[0] = '\0';
                return 0;
            }
            break;                 /* no more fields */
        }

        /* Determine if the field is