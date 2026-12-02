#include <stdbool.h>

int binary_search(const int *a, size_t n, int key) {
    size_t left = 0;
    size_t right = n;
    while (left < right) {
        size_t mid = left + (right - left) / 2;
        if (a[mid] < key)
            left = mid + 1;
        else if (a[mid] > key)
            right = mid;
        else
            return mid;
    }
    return -1;
}