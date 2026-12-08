#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    const char *p = line;
    int field = 0;
    size_t len = 0;

    while (*p) {
        if (field == idx) {
            break;
        }
        if (*p == '"') {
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
            if (*p == ',') p++;
        } else {
            const char *comma = strchr(p, ',');
            if (!comma) {
                return -1;
            }
            p = comma + 1;
        }
        field++;
    }

    if (*p == '\0') {
        return -1;
    }

    if (*p == '"') {
        p++;
        while (*p) {
            if (*p == '"') {
                if (*(p + 1) == '"') {
                    if (len + 1 < cap) out[len++] = '"';
                    p += 2;
                } else {
                    p++;
                    break;
                }
            } else {
                if (len + 1 < cap) out[len++] = *p;
                p++;
            }
        }
    } else {
        while (*p && *p != ',') {
            if (len + 1 < cap) out[len++] = *p;
            p++;
        }
    }

    if (cap > 0) out[len] = '\0';
    return (int)len;
}