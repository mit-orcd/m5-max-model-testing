#include <stddef.h>

void range_sums(const int *a, size_t n, const size_t *lo, const size_t *hi, size_t q, long long *out) {
    if (n == 0) {
        for (size_t i = 0; i < q; ++i) out[i] = 0;
        return;
    }

    long long *prefix_sum = (long long *)malloc((n + 1) * sizeof(long long));
    if (!prefix_sum) return;

    prefix_sum[0] = 0;
    for (size_t i = 0; i < n; ++i) {
        prefix_sum[i + 1] = prefix_sum[i] + a[i];
    }

    for (size_t i = 0; i < q; ++i) {
        out[i] = prefix_sum[hi[i] + 1] - prefix_sum[lo[i]];
    }

    free(prefix_sum);
}