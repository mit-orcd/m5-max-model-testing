#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap)
{
    const char *p = line;
    int field_no = 0;

    while (1) {
        if (field_no == idx) {
            /* copy the field into out, unescaping as needed */
            size_t out_len = 0;

            if (*p == '"') {                     /* quoted field */
                p++;                             /* skip opening quote */
                while (1) {
                    if (*p == '"' && *(p + 1) != '"') {
                        break;                     /* closing quote */
                    }
                    if (*p == '"' && *(p + 1) == '"') {
                        if (out_len < cap - 1) out[out_len++] = '"';
                        p += 2;                    /* escaped quote */
                        continue;
                    }
                    if (*p == '\0' || *p == ',') {
                        break;                     /* end of field */
                    }
                    if (out_len < cap - 1) out[out_len++] = *p;
                    p++;
                }
                if (*p == '"') p++;               /* consume closing quote */
            } else {                              /* unquoted field */
                while (*p != ',' && *p != '\0') {
                    if (out_len < cap - 1) out[out_len++] = *p;
                    p++;
                }
            }
            out[out_len] = '\0';
            return (int)out_len;
        }

        /* skip the field */
        if (*p == '"') {
            p++;                                 /* opening quote */
            while (1) {
                if (*p == '"' && *(p + 1) != '"') {
                    break;                         /* closing quote */
                }
                if (*p == '"' && *(p + 1) == '"') {
                    p += 2;                        /* escaped quote */
                    continue;
                }
                if (*p == '\0' || *p == ',') {
                    break;                         /* end of field */
                }
                p++;
            }
            if (*p == '"') p++;                   /* consume closing quote */
        } else {
            while (*p != ',' && *p != '\0') p++;
        }

        if (*p == '\0')
            break;                               /* reached end of line */

        p++;                                     /* skip comma */
        field_no++;
    }

    return -1;                                 /* idx out of range */
}