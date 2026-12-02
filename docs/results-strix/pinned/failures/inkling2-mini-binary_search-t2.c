int binary_search(const int *a, int n, int key)
{
    if (a == NULL || n <= 0)
        return -1;

    int lo = 0;
    int hi = n - 1;

    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        if (a[mid] == key)
            return mid;
        if (a[mid] < key)
            lo = mid + 1;
        else
            hi = mid - 1;
    }

    return -1;
}