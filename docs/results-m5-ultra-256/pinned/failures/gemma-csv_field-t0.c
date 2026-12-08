```c
#include <stddef.h>
#include <stdbool.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) return -1;

    int current_idx = 0;
    const char *p = line;

    while (true) {
        bool in_quotes = false;
        size_t written = 0;
        bool field_found = false;

        // Check if we are at the start of a field
        // If p is not at start of line, we must skip the previous field
        if (p != line) {
            // This logic is handled by the loop structure below
        }

        // We need to find the start of the target field.
        // Instead of a complex skip, we iterate field by field.
        
        // Logic: Find the boundaries of the current field
        const char *field_start = p;
        bool field_in_quotes = false;
        const char *curr = p;

        // If the field starts with a quote
        if (*curr == '"') {
            field_in_quotes = true;
            curr++; // skip opening quote
            while (*curr != '\0') {
                if (*curr == '"') {
                    if (*(curr + 1) == '"') {
                        // Escaped quote
                        curr += 2;
                    } else {
                        // End of quoted field
                        curr++;
                        break;
                    }
                } else {
                    curr++;
                }
                if (!field_in_quotes) break; // Should not happen in valid CSV
            }
            // After quoted field, must be comma or end of string
            if (*curr == ',') curr++;
            else if (*curr != '\0') {
                // Malformed: text after closing quote before comma
                // RFC 4180 says quoted fields are followed by delimiter
            }
        } else {
            // Unquoted field
            while (*curr != '\0' && *curr != ',') {
                curr++;
            }
            if (*curr == ',') curr++;
        }

        if (current_idx == idx) {
            // We found our field. Now unescape it into 'out'
            const char *src = p;
            bool is_quoted = (*src == '"');
            if (is_quoted) src++;

            size_t limit = cap - 1;
            while (*src != '\0' && written < limit) {
                if (is_quoted && *src == '"') {
                    if (*(src + 1) == '"') {
                        // Double quote -> single quote
                        if (written < limit) {
                            out[written++] = '"';
                        }
                        src += 2;
                    } else {
                        // End of quoted field
                        src++;
                        break;
                    }
                } else if (is_quoted && (src[0] == '\0' || src[-1] == '"' && src[0] == '"')) {
                    // This is a simplified check; the loop condition handles it
                    break;
                } else {
                    // Check if we hit the delimiter or end of string
                    // But only if we aren't in a quoted context
                    if (!is_quoted && (*src == ',' || *src == '\0')) break;
                    
                    out[written++] = *src;
                    src++;
                }
            }
            // Re-parse logic to ensure we handle the unescaping correctly
            // Let's use a cleaner approach for the actual extraction
            
            // Reset 'out' and 'written' for a clean pass
            written = 0;
            src = p;
            is_quoted = (*src == '"');
            if (is_quoted) src++;

            while (*src != '\0' && written < limit) {
                if (is_quoted && *src == '"') {
                    if (*(src + 1) == '"') {
                        out[written++] = '"';
                        src += 2;
                    } else {
                        src++; // skip closing quote
                        break;
                    }
                } else {
                    // If unquoted, stop at comma
                    if (!is_quoted && (*src == ',' || *src == '\0')) break;
                    out[written++] = *src;
                    src++;
                }
            }
            out[written]