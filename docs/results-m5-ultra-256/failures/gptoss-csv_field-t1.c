#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (cap == 0) return -1;          /* cannot store anything */
    size_t out_len = 0;               /* number of unescaped chars written */
    int field = 0;                    /* current field index */
    const char *p = line;
    int found = 0;

    while (*p != '\0') {
        /* Start of a new field */
        if (field == idx) found = 1;

        if (*p == '"') {                /* quoted field */
            p++;                         /* skip opening quote */
            while (*p != '\0') {
                if (*p == '"') {
                    if (*(p + 1) == '"') { /* escaped quote */
                        if (found && out_len + 1 < cap) out[out_len++] = '"';
                        p += 2;
                    } else {                 /* closing quote */
                        p++;
                        break;
                    }
                } else {
                    if (found && out_len + 1 < cap) out[out_len++] = *p;
                    p++;
                }
            }
        } else {                        /* unquoted field */
            while (*p != '\0' && *p != ',') {
                if (found && out_len + 1 < cap) out[out_len++] = *p;
                p++;
            }
        }

        /* Skip comma delimiter */
        if (*p == ',') p++;

        /* If we have already written the target field, we can stop parsing */
        if (found) {
            /* Move past the rest of the current field in case we didn't fully parse */
            while (*p != '\0' && *p != ',') p++;
            break;
        }

        field++;
    }

    if (!found) return -1;            /* idx out of range */

    /* Ensure null termination */
    out[out_len < cap ? out_len : cap - 1] = '\0';

    return (int)out_len;
}