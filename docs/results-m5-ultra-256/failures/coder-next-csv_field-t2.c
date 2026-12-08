#include <stddef.h>
#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) {
        return -1;
    }

    size_t i = 0;      // current position in line
    size_t field_num = 0; // field counter (0-based)
    size_t out_pos = 0;  // position in output buffer

    // Skip leading whitespace (not part of RFC-4180, but common in implementations)
    // According to RFC-4180, no leading whitespace is allowed before the first field
    // So we stick strictly to RFC-4180: no skipping of whitespace

    while (1) {
        // Skip to next field
        if (field_num == (size_t)idx) {
            // Start extracting the target field
            break;
        }

        // Skip current field
        if (line[i] == '"') {
            // Quoted field: skip until closing quote
            i++; // skip opening quote
            while (line[i] != '\0' && line[i] != '\n') {
                if (line[i] == '"') {
                    if (line[i+1] == '"') {
                        // Escaped quote
                        i += 2;
                    } else {
                        // End of quoted field
                        i++;
                        break;
                    }
                } else {
                    i++;
                }
            }
        } else {
            // Unquoted field: skip until comma or end
            while (line[i] != '\0' && line[i] != ',' && line[i] != '\n') {
                i++;
            }
        }

        // Skip comma if present
        if (line[i] == ',') {
            i++;
        } else if (line[i] == '\0' || line[i] == '\n') {
            // End of line before reaching target index
            return -1;
        }

        field_num++;
    }

    // Now extract the field at index idx
    if (line[i] == '"') {
        // Quoted field
        i++; // skip opening quote
        while (line[i] != '\0' && line[i] != '\n' && line[i] != '"') {
            if (out_pos < cap - 1) {
                out[out_pos++] = line[i];
            }
            i++;
        }

        // Handle quoted field ending
        if (line[i] == '"') {
            i++; // consume closing quote
            // Check for doubled quote inside quoted field
            // But we need to handle escaped quotes specially
            // Re-read the logic: within quoted field, "" -> "
            // So when we see a quote, check if next is also quote
            // Let's restart extraction with proper unescaping
            i--; // go back to start of quoted region
            i++; // skip opening quote again
            out_pos = 0;
            while (line[i] != '\0' && line[i] != '\n') {
                if (line[i] == '"') {
                    if (line[i+1] == '"') {
                        // Escaped quote
                        if (out_pos < cap - 1) {
                            out[out_pos++] = '"';
                        }
                        i += 2;
                    } else {
                        // End of quoted field
                        i++;
                        break;
                    }
                } else {
                    if (out_pos < cap - 1) {
                        out[out_pos++] = line[i];
                    }
                    i++;
                }
            }

            // Skip trailing comma if present
            if (line[i] == ',') {
                i++;
            } else if (line[i] == '\0' || line[i] == '\n') {
                // End of line
            }

            // Null-terminate
            out[out_pos] = '\0';
            return (int)out_pos;
        }
    } else {
        // Unquoted field: copy until comma or end
        out_pos = 0;
        while (line[i] != '\0' && line[i] != ',' && line[i] != '\n') {
            if (out_pos < cap - 1) {
                out[out_pos++] = line[i];
            }
            i++;
        }

        // Skip comma if present
        if (line[i] == ',') {
            i++;
        } else if (line[i] == '\0' || line[i] == '\n') {
            // End of line
        }

        // Null-terminate
        out[out_pos] = '\0';
        return (int)out_pos;
    }

    // Shouldn't reach here in normal cases, but for safety
    out[out_pos] = '\0';
    return (int)out_pos;
}