#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) return -1;

    const char *p = line;
    int field = 0;
    size_t len = 0;

    while (*p) {
        if (field == idx) {
            int in_quotes = 0;
            if (*p == '"') {
                in_quotes = 1;
                p++;
            }

            while (*p) {
                if (in_quotes) {
                    if (*p == '"') {
                        if (*(p + 1) == '"') {
                            if (len + 1 < cap) out[len++] = '"';
                            p += 2;
                        } else {
                            break;
                        }
                    } else {
                        if (len + 1 < cap) out[len++] = *p;
                        p++;
                    }
                } else {
                    if (*p == ',') break;
                    if (len + 1 < cap) out[len++] = *p;
                    p++;
                }
            }

            out[len] = '\0';
            return (int)len;
        }

        if (*p == '"') {
            int in_quotes = 1;
            p++;
            while (*p) {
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
            while (*p && *p != ',') p++;
        }

        if (*p == ',') p++;
        field++;
    }

    return -1;
}