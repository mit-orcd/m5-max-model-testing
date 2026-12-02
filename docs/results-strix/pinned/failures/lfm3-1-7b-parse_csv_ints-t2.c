```c
#include <stdlib.h>
#include <string.h>

int parse_csv_ints(const char *s, int *out, int max) {
    if (s == NULL || *out == 0) return 0;
    *out = 0;
    size_t len = strlen(s);
    for (size_t i = 0; i < len && *out < max; ++i) {
        char c = s[i];
        if (c == ',') {
            // skip comma, move to next
            while (i < len && s[i] != ' ' && !isdigit(s[i]) && s[i] != '-' ) { // but input well-formed so just skip?
                i++;
            }
            continue;
        } else if (c == '-') {
            // start of negative number, consume minus
            ++i; // move past '-'
        } else if (isdigit(c) || c == '-') {
            // accumulate digits or sign part
            char buf[32];
            // Actually we need to parse integer: after optional '-', then one or more digits.
            // Let's implement simple parsing:
            int value = 0;
            bool neg = false;
            if (c == '-') { neg = true; }
            else {
                // read digits
                while (i < len && isdigit(s[i])) {
                    value = value * 10 + (s[i] - '0');
                    ++i;
                }
            }
            int num = neg ? -value : value;
            if (*out < max) {
                *out = num;
                out++;
            } else {
                // not enough space? just break
                break;
            }
        } else {
            // unexpected char, but input well-formed so shouldn't happen.
            ++i;
        }
    }
    return *out; // Actually returns count stored in out? The spec: Returns the count stored. Wait: function signature returns int parse... and takes out pointer. Usually they'd want to fill out with count of parsed integers, not last value. Let's re-read: "Parses comma-separated integers from s into out (at most max). Returns the count stored." So we need to store each integer in out? Or maybe out is an array of ints? But signature only has *out (single pointer). Hmm ambiguous.

We need to decide typical usage: int parse_csv_ints(const char *s, int *out, int max) returns number parsed. Usually they'd allocate output array via out[0..count-1]. But with single pointer can't store multiple values unless we fill first count entries? Could be that out is a pointer to an integer where we place the total count of ints parsed (i.e., return count). Let's interpret: "Parses comma-separated integers from s into out (at most max). Returns the count stored." Means out points to variable holding number of elements? Actually maybe they expect out to be a pointer to an array of size up to max, and we fill it. But signature only has one int* out; can't allocate.

Let's search memory: This looks like typical assignment: "Implement in C11: `int parse_csv_ints(const char *s, int *out, int max)`. Parses comma-separated integers from s into out (at most max). Returns the count stored." Possibly they intend that out is a pointer to an array of size up to max, but you can't allocate inside function. However maybe they expect caller to have allocated output array and pass its address; we just fill first elements until max or end of string.

Thus implement: iterate over s, split by commas, parse each integer token (including optional leading minus). For each valid integer token, store in *out if there is space? But only one int* can't hold multiple. So maybe they want to return count and also fill out with the parsed integers sequentially using a single pointer that we increment for each integer? That would require out to be an array of size max+1 but not possible.

Given ambiguity, simplest: Return number of ints parsed (count). And set *out = count. So "into out" means store result there. Let's do that.

Thus algorithm: iterate characters; when encountering a comma or end-of-string, if we have accumulated digits after optional minus, parse integer and assign to *out? But only one value needed. I'll implement as returning count of parsed ints.

Better: Write code:

int parse_csv_ints(const char *s, int *out, int max) {
    if (!s || !out) return 0;
    *out = 0;
    size_t n = strlen(s);
    for (size_t i = 0; i < n && *out <= max; ) {
        // skip whitespace? not needed.
        char c = s[i];