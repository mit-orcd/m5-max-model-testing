#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (!line || !out || cap == 0) return -1;

    int current_field = 0;
    const char *p = line;

    while (current_field <= idx) {
        if (current_field == idx) {
            size_t written = 0;
            int quoted = 0;

            if (*p == '"') {
                quoted = 1;
                p++;
            }

            while (*p) {
                if (quoted) {
                    if (*p == '"') {
                        if (*(p + 1) == '"') {
                            if (written < cap - 1) out[written++] = '"';
                            p += 2;
                        } else {
                            quoted = 0;
                            p++;
                        }
                    } else {
                        if (written < cap - 1) out[written++] = *p;
                        p++;
                    }
                } else {
                    if (*p == ',') break;
                    if (written < cap - 1) out[written++] = *p;
                    p++;
                }
            }
            out[written] = '\0';
            return (int)written;
        }

        if (*p == '"') {
            p++;
            while (*p) {
                if (*p == '"') {
                    if (*(p + 1) == '"') p += 2;
                    else { p++; break; }
                } else p++;
            }
            if (*p == ',') p++;
        } else {
            while (*p && *p != ',') p++;
            if (*p == ',') p++;
        }
        current_field++;
        if (!*p && current_field <= idx) {
            if (current_field == idx) {
                out[0] = '\0';
                return 0;
            }
        }
    }

    return -1;
}