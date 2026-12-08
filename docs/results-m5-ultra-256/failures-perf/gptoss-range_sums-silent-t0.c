#include <stddef.h>
#include <stdint.h>

void range_sums(const int *a, size_t n,
                const size_t *lo, const size_t *hi, size_t q,
                long long *out)
{
    /* Allocate prefix sum array of size n+1 */
    long long *prefix = (long long *)malloc((n + 1) * sizeof(long long));
    if (!prefix) {
        /* Handle allocation failure: set all outputs to 0 */
        for (size_t i = 0; i < q; ++i) {
            out[i] = 0;
        }
        return;
    }

    prefix[0] = 0;
    for (size_t i = 0; i < n; ++i) {
        prefix[i + 1] = prefix[i] + (long long)a[i];
    }

    for (size_t i = 0; i < q; ++i) {
        size_t l = lo[i];
        size_t h = hi[i];
        /* Since lo[i] <= hi[i] < n, indices are valid */
        out[i] = prefix[h + 1] - prefix[l];
    }

    free(prefix);
}