#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap)
{
    if (cap == 0 || line == NULL || out == NULL)
        return -1;

    int field = 0;
    const char *p = line;
    size_t out_pos = 0;
    size_t out_len = 0;

    while (1) {
        /* Start of a field */
        int quoted = 0;
        if (*p == '"') {
            quoted = 1;
            p++;
        }

        /* Parse the field */
        while (*p) {
            if (quoted) {
                if (*p == '"') {
                    if (*(p + 1) == '"') {          /* escaped quote */
                        if (field == idx && out_pos < cap - 1)
                            out[out_pos++] = '"';
                        out_len++;
                        p += 2;
                        continue;
                    } else {                        /* end of quoted field */
                        p++;
                        break;
                    }
                } else {                            /* normal quoted char */
                    if (field == idx && out_pos < cap - 1)
                        out[out_pos++] = *p;
                    out_len++;
                    p++;
                }
            } else {                                /* unquoted field */
                if (*p == ',') {                    /* end of field */
                    break;
                } else {
                    if (field == idx && out_pos < cap - 1)
                        out[out_pos++] = *p;
                    out_len++;
                    p++;
                }
            }
        }

        /* Field finished */
        if (field == idx)
            break;          /* target field processed */

        if (*p == '\0')
            break;          /* no more fields */

        /* Skip the comma separator */
        if (*p == ',')
            p++;

        field++;
    }

    if (field != idx)
        return -1;          /* idx out of range */

    /* Null‑terminate the output */
    if (out_pos < cap - 1)
        out[out_pos] = '\0';
    else
        out[cap - 1] = '\0';

    return (int)out_len;
}