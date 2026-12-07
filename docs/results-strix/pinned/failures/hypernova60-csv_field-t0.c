#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap)
{
    if (!line || !out || cap == 0 || idx < 0)
        return -1;

    const char *p = line;
    size_t field_idx = 0;

    while (1) {
        /* End of line – no more fields */
        if (p[0] == '\0')
            break;

        /* Empty field (two commas in a row or leading comma) */
        if (p[0] == ',') {
            if (field_idx == idx) {
                out[0] = '\0';
                return 0;
            }
            ++field_idx;
            ++p;                     /* skip the comma */
            continue;
        }

        /* Quoted field */
        if (p[0] == '"') {
            ++p;                     /* opening quote */
            size_t out_len = 0;
            size_t total_len = 0;

            while (1) {
                if (p[0] == '\0')
                    break;            /* malformed line */

                if (p[0] == '"') {
                    if (p[1] == '"') {               /* escaped quote */
                        ++total_len;
                        if (out_len < cap - 1)
                            out[out_len++] = '"';
                        p += 2;
                        continue;
                    } else {
                        ++p;                         /* closing quote */
                        break;
                    }
                }

                ++total_len;
                if (out_len < cap - 1)
                    out[out_len++] = *p;
                ++p;
            }
        } else {                     /* Unquoted field */
            size_t out_len = 0;
            size_t total_len = 0;

            while (p[0] != ',' && p[0] != '\0') {
                ++total_len;
                if (out_len < cap - 1)
                    out[out_len++] = *p;
                ++p;
            }
        }

        /* If this is the requested field, finish */
        if (field_idx == idx) {
            out[0] = '\0';
            return (int)total_len;
        }

        ++field_idx;

        if (p[0] == ',') {          /* more fields follow */
            ++p;                     /* skip the comma */
            if (p[0] == '\0') {     /* trailing empty field */
                if (field_idx == idx) {
                    out[0] = '\0';
                    return 0;
                }
                ++field_idx;
                break;
            }
            continue;
        } else {
            break;                    /* reached end of line */
        }
    }

    return -1;                     /* idx out of range */
}