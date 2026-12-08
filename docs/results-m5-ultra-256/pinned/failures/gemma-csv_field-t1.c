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
                // RFC 4180 is strict, but we'll treat as end of field
            }
        } else {
            // Unquoted field
            while (*curr != '\0' && *curr != ',') {
                curr++;
            }
            if (*curr == ',') curr++;
        }

        if (current_idx == idx) {
            // We found our field. Now unescape it into 'out'.
            const char *src = p;
            size_t out_len = 0;
            bool is_quoted = (*src == '"');
            
            if (is_quoted) src++;

            while (*src != '\0') {
                if (is_quoted && *src == '"') {
                    if (*(src + 1) == '"') {
                        // Escaped quote
                        if (out_len < cap - 1) out[out_len++] = '"';
                        src += 2;
                        continue;
                    } else {
                        // End of quoted field
                        src++;
                        break;
                    }
                } else if (!is_quoted && *src == ',') {
                    break;
                } else {
                    if (out_len < cap - 1) out[out_len++] = *src;
                    src++;
                }
                
                // If we hit the end of the field boundary (comma or end of string)
                // we must stop. The 'curr' pointer calculated above marks the end.
                if (src == curr) break;
            }
            out[out_len] = '\0';
            return (int)out_len;
        }

        // Move to next field
        p = curr;
        current_idx++;

        if (*p == '\0' && current_idx <= idx) {
            // If we reached end of string but haven't reached idx, 
            // check if the last field was empty (trailing comma)
            // Actually, if *p is \0, we've already consumed the delimiter or end.
            // If we are here, it means the last field was the one we just processed.
            // If idx is higher, it's out of range.
            if (current_idx <= idx) return -1;
        }
        
        // If we reached end of string and haven't found idx
        if (*p == '\0' && current_idx <= idx) return -1;
        // Special case: if line ends with comma, there is one more empty field
        // But the loop logic handles this via the 'curr' advancement.