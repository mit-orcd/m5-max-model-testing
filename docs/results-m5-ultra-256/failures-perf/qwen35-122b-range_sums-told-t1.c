#include <stddef.h>

void range_sums(const int *a, size_t n, const size_t *lo, const size_t *hi, size_t q, long long *out) {
    // Precompute prefix sums: prefix[i] = a[0] + ... + a[i-1]
    // prefix[0] = 0
    // Sum of a[l..r] inclusive = prefix[r+1] - prefix[l]
    // We use a static array allocation on the stack is unsafe for large n, so we use dynamic allocation.
    // However, to avoid malloc overhead and potential failure in constrained environments, 
    // and given the constraints (n in hundreds of thousands), we can use a dynamic array.
    // But the problem asks for a function implementation. Let's use a dynamic array for prefix sums.
    
    // Allocate prefix array of size n+1
    long long *prefix = (long long *)malloc((n + 1) * sizeof(long long));
    if (!prefix) {
        // In a real scenario, handle error. For this function, we assume successful allocation 
        // or rely on caller to ensure memory. If allocation fails, we cannot proceed safely.
        // Given the prompt constraints, we assume memory is available.
        return;
    }

    prefix[0] = 0;
    for (size_t i = 0; i < n; ++i) {
        prefix[i+1] = prefix[i] + a[i];
    }

    for (size_t i = 0; i < q; ++i) {
        size_t l = lo[i];
        size_t r = hi[i];
        // Sum from a[l] to a[r] inclusive is prefix[r+1] - prefix[l]
        out[i] = prefix[r+1] - prefix[l];
    }

    free(prefix);
}