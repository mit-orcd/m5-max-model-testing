#include <stddef.h>
#include <string.h>

/*
 * Extracts the idx‑th (0‑based) CSV field from `line` into `out`.
 * `out` must have capacity `cap` (including the terminating NUL).
 * Quoted fields may contain commas and doubled quotes ("" → ").
 * Returns the unescaped length of the field, or -1 if idx is out of range.
 */
int csv_field(const char *line, int idx, char *out, size_t cap)
{
    if (!line || !out || cap == 0)
        return -1;

    const char *p = line;
    int field_no = 0;
    size_t out_len = 0;          /* length of the field (unescaped) */
    size_t out_cap = cap - 1;    /* space for characters, leave room for NUL */

    while (1) {
        /* Determine if the field is quoted */
        if (*p == '"') {
            const char *field_start = p + 1;   /* after opening quote */
            const char *field_end = field_start;

            while (*field_end) {
                if (*field_end == '"') {
                    if (*(field_end + 1) == '"') {
                        /* escaped quote */
                        ++field_end;   /* skip the escaped quote */
                    } else {
                        /* closing quote */
                        break;
                    }
                }
                ++field_end;
            }

            /* If we reached end without closing quote, treat the rest as the field */
            if (!*field_end) {
                field_end = field_start + strlen(field_start);
            }

            /* Copy (unescaping) */
            const char *src = field_start;
            while (src < field_end) {
                if (*src == '"' && *(src + 1) == '"') {
                    if (out_len < out_cap) {
                        out[out_len++] = '"';
                    }
                    src += 2;
                } else {
                    if (out_len < out_cap) {
                        out[out_len++] = *src;
                    }
                    ++src;
                }
            }

            /* Advance past the closing quote (if present) */
            if (*field_end == '"')
                p = field_end + 1;
            else
                p = field_end;   /* reached end of line */

        } else {
            const char *field_start = p;
            const char *field_end = field_start;

            while (*field_end && *field_end != ',')
                ++field_end;

            /* Copy */
            const char *src = field_start;
            while (src < field_end) {
                if (out_len < out_cap)
                    out[out_len++] = *src;
                ++src;
            }

            p = field_end;
        }

        /* If we have just processed the requested field, finish */
        if (field_no == idx) {
            out[out_len < out_cap ? out_len : out_cap] = '\0';
            return (int)out_len;
        }

        ++field_no;

        /* If we are at a comma, skip it */
        if (*p == ',')
            ++p;
        else if (*p == '\0')
            break;   /* end of line */
    }

    /* Requested index not found */
    return -1;
}