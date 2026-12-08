#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) return -1;

    const char *p = line;
    int field_idx = 0;

    for (;;) {
        int is_quoted = 0;
        size_t out_len = 0;

        if (*p == '"') {
            is_quoted = 1;
            p++;
        }

        if (is_quoted) {
            while (*p != '\0') {
                if (*p == '"') {
                    if (p[1] == '"') {
                        /* doubled quote -> single quote */
                        if (out_len + 1 < cap) {
                            out[out_len++] = '"';
                        }
                        p += 2;
                    } else {
                        /* closing quote */
                        p++;
                        break;
                    }
                } else {
                    if (out_len + 1 < cap) {
                        out[out_len++] = *p;
                    }
                    p++;
                }
            }
        } else {
            while (*p != '\0' && *p != ',' && *p != '"') {
                if (out_len + 1 < cap) {
                    out[out_len++] = *p;
                }
                p++;
            }
        }

        /* NUL-terminate */
        out[out_len] = '\0';

        if (field_idx == idx) {
            return (int)out_len;
        }

        /* After the field, expect a comma or end of line */
        if (*p == ',') {
            p++;
            field_idx++;
            continue;
        } else {
            /* End of line: no more fields */
            return -1;
        }
    }
}