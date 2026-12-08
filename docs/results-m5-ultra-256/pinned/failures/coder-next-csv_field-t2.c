#include <stddef.h>
#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) {
        return -1;
    }

    const char *p = line;
    int field = 0;
    int in_quotes = 0;
    size_t out_pos = 0;

    while (*p != '\0') {
        if (field == idx) {
            if (out_pos < cap - 1) {
                out[out_pos++] = *p;
            }
            if (*p == '"') {
                if (p[1] == '"') {
                    p++;
                    if (out_pos < cap - 1) {
                        out[out_pos++] = '"';
                    }
                } else {
                    in_quotes = !in_quotes;
                }
            } else if (*p == ',' && !in_quotes) {
                break;
            }
        } else {
            if (*p == '"') {
                in_quotes = !in_quotes;
            } else if (*p == ',' && !in_quotes) {
                field++;
                if (field > idx) {
                    break;
                }
            }
        }
        p++;
    }

    if (field != idx) {
        return -1;
    }

    out[out_pos] = '\0';
    return (int)out_pos;
}