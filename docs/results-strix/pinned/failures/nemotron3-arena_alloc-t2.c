#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

typedef struct {
    size_t size;
    int free;
} header_t;

static header_t *header_from_ptr(void *p) {
    return (header_t *)((uint8_t *)p - sizeof(header_t));
}

static void *ptr_from_header(header_t *h) {
    return (void *)((uint8_t *)h + sizeof(header_t));
}

static void *arena_buf = NULL;
static size_t arena_size = 0;

void arena_init(void *buf, size_t size) {
    arena_buf = buf;
    arena_size = size;
    if (size < sizeof(header_t)) {
        return;
    }
    header_t *h = (header_t *)arena_buf;
    h->size = size - sizeof(header_t);
    h->free = 1;
}

void *arena_alloc(size_t n) {
    if (n == 0) {
        return NULL;
    }
    size_t align = _Alignof(max_align_t);
    size_t offset = (sizeof(header_t) + align - 1) & ~(align - 1);
    size_t total = offset + n;
    if (total > arena_size) {
        return NULL;
    }
    uint8_t *ptr = arena_buf;
    while ((uintptr_t)ptr < (uintptr_t)arena_buf + arena_size) {
        header_t *h = (header_t *)ptr;
        if (!h->free) {
            ptr += sizeof(header_t) + h->size;
            continue;
        }
        size_t avail = h->size;
        if (avail >= total) {
            h->free = 0;
            if (avail > total + sizeof(header_t)) {
                header_t *new_h = (header_t *)(ptr + total);
                new_h->size = avail - total - sizeof(header_t);
                new_h->free = 1;
                h->size = total - sizeof(header_t);
            }
            return ptr_from_header(h);
        }
        ptr += sizeof(header_t) + h->size;
    }
    return NULL;
}

void arena_free(void *p) {
    if (p == NULL) {
        return;
    }
    header_t *h = header_from_ptr(p);
    h->free = 1;
    uint8_t *base = arena_buf;
    uint8_t *end = base + arena_size;
    uint8_t *curr = base;
    while ((uintptr_t)curr < (uintptr_t)end) {
        header_t *h_curr = (header_t *)curr;
        if (!h_curr->free) {
            curr += sizeof(header_t) + h_curr->size;
            continue;
        }
        uint8_t *next = curr + sizeof(header_t) + h_curr->size;
        if ((uintptr_t)next >= (uintptr_t)end) {
            break;
        }
        header_t *h_next = (header_t *)next;
        if (h_next->free) {
            h_curr->size += sizeof(header_t) + h_next->size;
            curr = next;
            continue;
        }
        break;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (p == NULL) {
        return arena_alloc(n);
    }
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    header_t *h = header_from_ptr(p);
    size_t old_size = h->size;
    size_t align = _Alignof(max_align_t);
    size_t offset = (sizeof(header_t) + align - 1) & ~(align - 1);
    size_t total_needed = offset + n;
    if (h->size >= total_needed) {
        return p;
    }
    uint8_t *base = arena_buf;
    uint8_t *end = base + arena_size;
    uint8_t *curr_ptr = (uint8_t *)h;
    uint8_t *next_ptr = curr_ptr + sizeof(header_t) + h->size;
    if ((uintptr_t)next_ptr < (uintptr_t)end) {
        header_t *h_next = (header_t *)next_ptr;
        if (h_next->free) {
            size_t avail = h->size + sizeof(header_t) + h_next->size;
            if (avail >= total_needed) {
                h->size = avail - sizeof(header_t);
                h_next->free = 0;
                if (avail > total_needed + sizeof(header_t)) {
                    header_t *new_h = (header_t *)(curr_ptr + total_needed);
                    new_h->size = avail - total_needed - sizeof(header_t);
                    new_h->free = 1;
                    h->size = total_needed - sizeof(header_t);
                }
                return p;
            }
        }
    }
    void *new_p = arena_alloc(n);
    if (new_p == NULL) {
        return NULL;
    }
    size_t copy_size = old_size < n ? old_size : n;
    memcpy(new_p, p, copy_size);
    arena_free(p);
    return new_p;
}