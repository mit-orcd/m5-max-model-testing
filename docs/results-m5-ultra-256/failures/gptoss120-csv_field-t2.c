#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap)
{
    if (!line || idx < 0)
        return -1;

    size_t out_pos = 0;
    int cur = 0;
    const char *p = line;

    while (1) {
        if (*p == '\0')
            break;                      /* no more fields */

        int quoted = (*p == '"');
        size_t field_len = 0;
        const char *q = p;

        if (quoted) {
            q++;                         /* skip opening quote */
            while (*q) {
                if (*q == '"') {
                    if (*(q + 1) == '"') {          /* escaped quote */
                        field_len++;
                        if (cur == idx && out && out_pos + 1 < cap)
                            out[out_pos++] = '"';
                        q += 2;
                    } else {                        /* closing quote */
                        q++;
                        break;
                    }
                } else {
                    field_len++;
                    if (cur == idx && out && out_pos + 1 < cap)
                        out[out_pos++] = *q;
                    ++q;
                }
            }
            while (*q && *q != ',')      /* skip any characters up to next comma */
                ++q;
        } else {
            while (*q && *q != ',') {
                field_len++;
                if (cur == idx && out && out_pos + 1 < cap)
                    out[out_pos++] = *q;
                ++q;
            }
        }

        if (cur == idx) {
            if (cap)
                out[out_pos] = '\0';
            return (int)field_len;
        }

        if (*q == ',')
            ++q;                         /* move past delimiter */
        p = q;
        ++cur;
    }

    if (cap)
        out[0] = '\0';
    return -1;                           /* idx out of range */
}