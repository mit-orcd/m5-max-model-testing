#include <stddef.h>
#include <stdlib.h>

void range_sums(const int *a, size_t n,
                const size_t *lo, const size_t *hi,
                size_t q, long long *out)
{
    /* Allocate prefix sum array of size n+1 */
    long long *prefix = malloc((n + 1) * sizeof(long long));
    if (!prefix) return;  /* Allocation failed – nothing to do */

    /* Compute prefix sums: prefix[i] = sum of a[0..i-1] */
    prefix[0] = 0;
    for (size_t i = 0; i < n; ++i) {
        prefix[i + 1] = prefix[i] + (long long)a[i];
    }

    /* Answer each query in O(1) using the prefix sums */
    for (size_t i = 0; i < q; ++i) {
        out[i] = prefix[hi[i] + 1] - prefix[lo[i]];
    }

    free(prefix);
}