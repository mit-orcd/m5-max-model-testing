#include <ctype.h>

int atoi_strict(const char *s, int *out) {
    if (s == NULL || out == NULL) {
        return -1;
    }

    const char *p = s;

    /* Skip leading whitespace? The prompt says "empty, junk, trailing chars".
       Usually "strict integer" implies no leading whitespace unless specified.
       However, standard atoi skips whitespace. "Not exactly one valid integer"
       suggests the string must consist ONLY of the integer representation.
       If we allow leading whitespace, " 123" is valid. If not, " 123" is junk.
       Given "strict", we assume no leading whitespace is allowed, or that
       whitespace counts as invalid content. Let's assume NO leading whitespace.
       But wait, standard atoi behavior often skips leading whitespace.
       Let's re-read: "parses ... from s ... returns -1 if s is not exactly one valid integer".
       If s is " 123", is that "exactly one valid integer"? No, it has a space.
       So we do not skip leading whitespace. */

    /* Check for empty string */
    if (*p == '\0') {
        return -1;
    }

    /* Check for optional sign */
    int sign = 1;
    if (*p == '-') {
        sign = -1;
        p++;
    } else if (*p == '+') {
        p++;
    }

    /* Must have at least one digit after optional sign */
    if (!isdigit((unsigned char)*p)) {
        return -1;
    }

    int val = 0;
    while (isdigit((unsigned char)*p)) {
        val = val * 10 + (*p - '0');
        p++;
    }

    /* Must not have trailing characters */
    if (*p != '\0') {
        return -1;
    }

    *out = val * sign;
    return 0;
}