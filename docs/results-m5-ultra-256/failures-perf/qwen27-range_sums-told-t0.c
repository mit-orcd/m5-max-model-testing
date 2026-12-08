#include <stddef.h>

void range_sums(const int *a, size_t n, const size_t *lo, const size_t *hi, size_t q, long long *out)
{
    if (n == 0 || q == 0) {
        return;
    }

    /* Build prefix sums: prefix[i] = a[0] + a[1] + ... + a[i-1], prefix[0] = 0 */
    long long *prefix = (long long *)__builtin_malloc((n + 1) * sizeof(long long));
    if (prefix == NULL) {
        return;
    }

    prefix[0] = 0;
    for (size_t i = 0; i < n; i++) {
        prefix[i + 1] = prefix[i] + (long long)a[i];
    }

    for (size_t i = 0; i < q; i++) {
        out[i] = prefix[hi[i] + 1] - prefix[lo[i]];
    }

    __builtin_free(prefix);
}