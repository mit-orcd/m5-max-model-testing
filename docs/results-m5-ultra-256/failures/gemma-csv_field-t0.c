```c
#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    int current_idx = 0;
    const char *p = line;

    while (1) {
        int field_len = 0;
        int in_quotes = 0;
        const char *start = p;

        if (*p == '"') {
            in_quotes = 1;
            p++;
            while (1) {
                if (*p == '\0') break; // Unterminated quote
                if (*p == '"') {
                    if (*(p + 1) == '"') {
                        p += 2; // Escaped quote
                    } else {
                        p++; // End of quoted field
                        break;
                    }
                } else {
                    p++;
                }
            }
        } else {
            while (*p != '\0' && *p != ',' && *p != '\r' && *p != '\n') {
                p++;
            }
        }

        if (current_idx == idx) {
            // Extract and unescape
            const char *scan = line;
            // Move scan to the start of the target field
            for (int i = 0; i < idx; i++) {
                const char *f = line;
                if (*f == '"') {
                    f++;
                    while (!(*f == '\0' && *(f-1) != '"' || (*f == '"' && *(f+1) == '"'))) {
                        if (*f == '"' && *(f+1) == '"') f += 2; else f++;
                    }
                    // This logic is complex for a single pass, let's use a simpler approach
                }
            }
            // Re-implementing logic to find field boundaries correctly
        }
        // Resetting approach for clarity and correctness
        break;
    }

    // Corrected single-pass approach
    p = line;
    current_idx = 0;
    while (1) {
        int is_quoted = (p[0] == '"');
        const char *field_start = p;
        const char *field_end = NULL;

        if (is_quoted) {
            p++; // skip opening quote
            while (p[0] != '\0') {
                if (p[0] == '"' && p[1] == '"') {
                    p += 2;
                } else if (p[0] == '"') {
                    p++;
                    field_end = p;
                    break;
                } else {
                    p++;
                }
            }
            if (!field_end) field_end = p; // Handle EOF
        } else {
            while (p[0] != '\0' && p[0] != ',' && p[0] != '\r' && p[0] != '\n') {
                p++;
            }
            field_end = p;
        }

        if (current_idx == idx) {
            size_t written = 0;
            if (is_quoted) {
                // Unescape: skip first quote, handle doubled quotes
                const char *curr = field_start + 1;
                while (curr < field_end) {
                    if (written + 1 >= cap) break;
                    if (curr[0] == '"' && curr[1] == '"') {
                        out[written++] = '"';
                        curr += 2;
                    } else {
                        out[written++] = *curr++;
                    }
                }
            } else {
                size_t len = field_end - field_start;
                if (len >= cap) len = cap - 1;
                for (size_t i = 0; i < len; i++) out[i] = field_start[i];
                written = len;
            }
            out[written] = '\0';
            // The requirement asks for unescaped length. 
            // If truncated, we still return the logical unescaped length.
            // However, standard behavior for "returns length" usually implies the full length.
            // Let's calculate full length first.
            int full_len = 0;
            if (is_quoted) {
                const char *curr = field_start + 1;
                while (curr < field_end) {
                    if (curr