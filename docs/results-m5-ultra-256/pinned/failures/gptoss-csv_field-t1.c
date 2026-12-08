#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) {
        return -1;
    }

    int field = 0;
    const char *p = line;
    size_t out_pos = 0;      /* position in out buffer */
    size_t out_len = 0;      /* unescaped length of the field */
    int found = 0;           /* whether the requested field was found */

    while (1) {
        /* Determine if this field is quoted */
        int quoted = 0;
        if (*p == '"') {
            quoted = 1;
            p++; /* skip opening quote */
        }

        /* Parse the field */
        while (*p) {
            if (quoted) {
                if (*p == '"') {
                    if (*(p + 1) == '"') {          /* escaped quote */
                        if (field == idx && out_pos < cap - 1) {
                            out[out_pos++] = '"';
                        }
                        out_len++;
                        p += 2;
                        continue;
                    } else {                         /* closing quote */
                        p++; /* skip closing quote */
                        break;
                    }
                } else { /* regular character inside quoted field */
                    if (field == idx && out_pos < cap - 1) {
                        out[out_pos++] = *p;
                    }
                    out_len++;
                    p++;
                }
            } else { /* unquoted field */
                if (*p == ',') { /* field separator */
                    break;
                } else {
                    if (field == idx && out_pos < cap - 1) {
                        out[out_pos++] = *p;
                    }
                    out_len++;
                    p++;
                }
            }
        }

        /* Handle the case where the line ends after a quoted field */
        if (quoted && *p == '\0') {
            /* nothing to do, just exit the inner loop */
        }

        /* Check if we have reached the requested field */
        if (field == idx) {
            found = 1;
            break;
        }

        /* Move past the comma separator if present */
        if (*p == ',') {
            p++; /* skip comma */
        } else {
            /* End of line reached */
            field++; /* count the last field (possibly empty) */
            break;
        }

        field++; /* move to next field */
    }

    /* Null-terminate the output buffer */
    if (cap > 0) {
        if (out_pos < cap - 1) {
            out[out_pos] = '\0';
        } else {
            out[cap - 1] = '\0';
        }
    }

    return found ? (int)out_len : -1;
}