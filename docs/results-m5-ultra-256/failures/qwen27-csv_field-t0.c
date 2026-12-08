#include <stddef.h>
#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) {
        return -1;
    }

    const char *p = line;
    int field_idx = 0;

    for (;;) {
        /* Skip leading whitespace? RFC 4180 does not allow leading/trailing
           whitespace in unquoted fields, but let's stick strictly to the spec.
           Actually, RFC 4180 says fields MAY be quoted. Unquoted fields
           cannot contain commas, quotes, or newlines.
           Let's just parse the field. */

        if (*p == '\0') {
            /* End of line. If we are looking for a field beyond the last one,
               it's out of range. But wait, if the line ends with a comma,
               there is an empty field after it.
               Example: "a,b," -> fields: "a", "b", ""
               If we are at the end of string, we have just finished parsing
               the previous field.
               If idx == field_idx, we need to return the empty field.
               But we only reach here if we haven't found the field yet.
               Let's restructure. */
            break;
        }

        /* Check if we are at the start of the field we want */
        if (field_idx == idx) {
            if (*p == '"') {
                /* Quoted field */
                p++; /* skip opening quote */
                size_t len = 0;
                while (*p != '\0') {
                    if (*p == '"') {
                        if (*(p + 1) == '"') {
                            /* Escaped quote */
                            if (len < cap - 1) {
                                out[len++] = '"';
                            }
                            p += 2;
                        } else {
                            /* Closing quote */
                            p++;
                            break;
                        }
                    } else {
                        if (len < cap - 1) {
                            out[len++] = *p;
                        }
                        p++;
                    }
                }
                out[len] = '\0';
                return (int)len;
            } else {
                /* Unquoted field */
                size_t len = 0;
                while (*p != '\0' && *p != ',') {
                    if (len < cap - 1) {
                        out[len++] = *p;
                    }
                    p++;
                }
                out[len] = '\0';
                return (int)len;
            }
        }

        /* We are not at the target field, so skip this field */
        if (*p == '"') {
            /* Quoted field */
            p++; /* skip opening quote */
            while (*p != '\0') {
                if (*p == '"') {
                    if (*(p + 1) == '"') {
                        p += 2;
                    } else {
                        p++;
                        break;
                    }
                } else {
                    p++;
                }
            }
        } else {
            /* Unquoted field */
            while (*p != '\0' && *p != ',') {
                p++;
            }
        }

        /* After the field, we should be at a comma or end of line */
        if (*p == ',') {
            p++;
            field_idx++;
        } else {
            /* End of line */
            break;
        }
    }

    /* If we exited the loop, check if we found the field */
    /* Actually, the logic above returns immediately when field_idx == idx.
       If we reach here, it means we ran out of fields. */
    return -1;
}