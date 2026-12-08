```c
#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    int current_idx = 0;
    const char *ptr = line;

    while (1) {
        int is_quoted = (ptr[0] == '"');
        size_t field_len = 0;
        const char *next_ptr = NULL;

        if (is_quoted) {
            ptr++; // skip opening quote
            while (*ptr) {
                if (*ptr == '"') {
                    if (ptr[1] == '"') {
                        // Escaped quote
                        if (out && field_len < cap - 1) out[field_len++] = '"';
                        ptr += 2;
                    } else {
                        // End of quoted field
                        ptr++;
                        break;
                    }
                } else {
                    if (out && field_len < cap - 1) out[field_len++] = *ptr;
                    ptr++;
                }
            }
            // After quoted field, move to next delimiter or end
            while (*ptr && *ptr != ',' && *ptr != '\r' && *ptr != '\n') ptr++;
            if (*ptr == ',') ptr++;
        } else {
            while (*ptr && *ptr != ',' && *ptr != '\r' && *ptr != '\n') {
                if (out && field_len < cap - 1) out[field_len++] = *ptr;
                ptr++;
                field_len++;
            }
            if (*ptr == ',') ptr++;
        }

        if (current_idx == idx) {
            if (out && cap > 0) out[field_len] = '\0';
            return (int)field_len;
        }

        if (current_idx == idx || *ptr == '\0' || *ptr == '\r' || *ptr == '\n') {
            if (current_idx == idx) return -1; // Should not happen logic-wise
            if (ptr[0] == '\0' || ptr[0] == '\r' || ptr[0] == '\n') return -1;
        }

        if (current_idx == idx) return -1;
        
        // If we reached end of line but haven't found idx
        if (ptr[0] == '\0' || ptr[0] == '\r' || ptr[0] == '\n') {
            return -1;
        }

        current_idx++;
        // If we just finished the last possible field
        if (ptr[0] == '\0') return -1;
    }
}

// Re-implementing with a cleaner state machine approach to handle the logic correctly
int csv_field(const char *line, int idx, char *out, size_t cap) {
    int current_idx = 0;
    const char *p = line;

    while (1) {
        int is_quoted = (p[0] == '"');
        size_t written = 0;
        const char *next_p = NULL;

        if (is_quoted) {
            p++; // skip "
            while (*p) {
                if (*p == '"') {
                    if (p[1] == '"') {
                        if (out && written < cap - 1) out[written++] = '"';
                        p += 2;
                    } else {
                        p++; // skip closing "
                        break;
                    }
                } else {
                    if (out && written < cap - 1) out[written++] = *p;
                    p++;
                }
            }
            // Advance to next comma or end
            while (*p && *p != ',' && *p != '\r' && *p != '\n') p++;
            if (*p == ',') p++;
        } else {
            while (*p && *p != ',' && *p != '\r' && *p != '\n') {
                if (out && written < cap - 1) out[written++] = *p;
                p++;
            }
            if (*p == ',') p++;
        }

        if (current_idx == idx) {
            if (out && cap > 0) out[written] = '\0';
            return (int)written;
        }

        if (*p == '\0' || *p == '\r' || *p ==