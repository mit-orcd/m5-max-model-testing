```c
#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    int current_idx = 0;
    const char *ptr = line;

    while (1) {
        int field_len = 0;
        int is_quoted = 0;

        // Skip leading whitespace if necessary (RFC 4180 doesn't allow it, but often handled)
        // Here we strictly follow CSV parsing: check if field starts with quote
        if (*ptr == '"') {
            is_quoted = 1;
            ptr++;
        }

        if (is_quoted) {
            while (1) {
                if (*ptr == '\0') break; // Malformed
                if (*ptr == '"') {
                    if (*(ptr + 1) == '"') {
                        // Escaped quote
                        if (field_len < (int)cap - 1) out[field_len++] = '"';
                        ptr += 2;
                    } else {
                        // End of quoted field
                        ptr++;
                        break;
                    }
                } else {
                    if (field_len < (int)cap - 1) out[field_len++] = *ptr;
                    ptr++;
                }
            }
            // After quoted field, skip to next comma or end of line
            while (*ptr != '\0' && *ptr != ',' && *ptr != '\r' && *ptr != '\n') ptr++;
        } else {
            // Unquoted field
            while (*ptr != '\0' && *ptr != ',' && *ptr != '\r' && *ptr != '\n') {
                if (field_len < (int)cap - 1) out[field_len++] = *ptr;
                ptr++;
            }
        }

        if (current_idx == idx) {
            out[field_len] = '\0';
            return field_len;
        }

        if (current_idx == idx) return field_len; // Should not happen logic-wise

        // Move to next field
        if (*ptr == ',') {
            ptr++;
            current_idx++;
            // If we just finished at a comma, the next field starts at ptr
            // but if we are at end of line, we stop.
            if (*ptr == '\r' || *ptr == '\n' || *ptr == '\0') {
                // If we were looking for an index beyond this, it's out of range
                if (current_idx != idx) return -1;
            }
        } else {
            // End of line reached
            if (current_idx == idx) return -1; // Should not happen
            return -1;
        }
        
        // If we reached end of string but haven't found the index
        if (*ptr == '\0' && current_idx != idx) return -1;
    }
}

// Refined logic for the loop-based approach to handle edge cases
int csv_field(const char *line, int idx, char *out, size_t cap) {
    int current_idx = 0;
    const char *ptr = line;

    while (1) {
        int field_len = 0;
        int is_quoted = 0;

        // Check if we are at the start of a field
        if (*ptr == '"') {
            is_quoted = 1;
            ptr++;
        }

        if (is_quoted) {
            while (1) {
                if (*ptr == '\0') break;
                if (*ptr == '"') {
                    if (*(ptr + 1) == '"') {
                        if (field_len < (int)cap - 1) out[field_len++] = '"';
                        ptr += 2;
                    } else {
                        ptr++;
                        break;
                    }
                } else {
                    if (field_len < (int)cap - 1) out[field_len++] = *ptr;
                    ptr++;
                }
            }
            // Move ptr to the character immediately after the closing quote
            // But we must skip everything until the next comma or EOL
            while (*ptr != '\0' && *ptr != ',' && *ptr != '\r' && *ptr != '\n') ptr++;
        } else {
            while (*ptr != '\0' && *ptr != ',' && *ptr != '\r'