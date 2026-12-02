#include <ctype.h>

int count_words(const char *s) {
    if (s == NULL) return 0;
    int count = 0;
    int in_word = 0;
    for (char *p = s; *p != '\0'; ) {
        if (*p != ' ' && !isspace((unsigned char)*p)) {
            if (!in_word) {
                count++;
                in_word = 1;
            }
            // continue counting characters of the word
        } else {
            if (in_word) {
                count++;
                in_word = 0;
            }
        }
        p++;
    }
    if (in_word) {
        count++;
    }
    return count;
}