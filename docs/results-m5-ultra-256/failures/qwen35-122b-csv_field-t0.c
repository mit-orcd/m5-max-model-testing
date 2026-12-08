#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    size_t out_idx = 0;
    int current_field = 0;
    int in_quotes = 0;
    size_t field_len = 0;

    if (idx < 0) return -1;
    if (cap == 0) {
        // Even if cap is 0, we still need to count the length to return it
        // But we can't store anything. We just iterate.
    }

    for (const char *p = line; *p != '\0'; ++p) {
        char c = *p;

        if (in_quotes) {
            if (c == '"') {
                // Check for escaped quote
                if (*(p + 1) == '"') {
                    // Escaped quote, consume next char and add single quote
                    ++p;
                    if (out_idx < cap - 1) {
                        out[out_idx++] = '"';
                    }
                    field_len++;
                } else {
                    // End of quoted field
                    in_quotes = 0;
                }
            } else {
                if (out_idx < cap - 1) {
                    out[out_idx++] = c;
                }
                field_len++;
            }
        } else {
            if (c == '"') {
                // Start of quoted field
                in_quotes = 1;
            } else if (c == ',') {
                // End of current field
                if (current_field == idx) {
                    if (out_idx < cap) {
                        out[out_idx] = '\0';
                    }
                    return (int)field_len;
                }
                current_field++;
                field_len = 0;
                out_idx = 0;
            } else {
                if (out_idx < cap - 1) {
                    out[out_idx++] = c;
                }
                field_len++;
            }
        }
    }

    // End of line reached
    if (current_field == idx) {
        if (out_idx < cap) {
            out[out_idx] = '\0';
        }
        return (int)field_len;
    }

    return -1;
}