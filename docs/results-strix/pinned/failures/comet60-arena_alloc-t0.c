#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ALIGN _Alignof(max_align_t)
#define ALIGN_MASK (ALIGN - 1)
#define ALIGN_UP(x) (((x) + ALIGN_MASK) & ~ALIGN_MASK)
#define ALIGN_DOWN(x) ((x) & ~ALIGN_MASK)

#define HEADER_SIZE ALIGN_UP(sizeof(uint64_t))

typedef struct {
    uint64_t size;   /* total size of this block, including header */
    uint64_t next;   /* offset of next block, or SIZE_T_MAX if last */
    uint8_t  free;   /* 1 if free, 0 if allocated */
} header_t;

static void *base = NULL;
static size_t total_size = 0;

static uint64_t offset_of(void *p) {
    return (uint64_t)((uint8_t *)p - (uint8_t *)base);
}

static void *ptr_of(uint64_t off) {
    return (void *)((uint8_t *)base + off);
}

static void set_header(void *p, uint64_t size, uint64_t next, uint8_t free) {
    header_t *h = (header_t *)p;
    h->size = size;
    h->next = next;
    h->free = free;
}

static header_t *get_header(void *p) {
    return (header_t *)p;
}

static void *get_payload(void *p) {
    return (void *)((uint8_t *)p + HEADER_SIZE);
}

static void coalesce_next(header_t *cur) {
    uint64_t next_off = cur->next;
    if (next_off == SIZE_T_MAX) return;
    header_t *next = get_header(ptr_of(next_off));
    if (next->free) {
        cur->size += next->size;
        cur->next = next->next;
    }
}

static void coalesce_prev(header_t *cur) {
    uint64_t off = offset_of(cur);
    uint64_t prev_off = 0;
    header_t *walk = get_header(ptr_of(0));
    while (walk->next != off) {
        if (walk->next == SIZE_T_MAX) return;
        prev_off = walk->next;
        walk = get_header(ptr_of(walk->next));
    }
    if (walk->free) {
        walk->size += cur->size;
        walk->next = cur->next;
    }
}

void arena_init(void *buf, size_t size) {
    if (buf == NULL || size < HEADER_SIZE) return;
    base = buf;
    total_size = size;
    set_header(buf, size, SIZE_T_MAX, 1);
}

void *arena_alloc(size_t n) {
    if (n == 0 || base == NULL) return NULL;
    size_t total = ALIGN_UP(n + HEADER_SIZE);
    if (total > total_size) return NULL;

    uint64_t off = 0;
    header_t *cur = get_header(ptr_of(0));
    header_t *best = NULL;
    uint64_t best_off = 0;

    while (1) {
        if (cur->free && cur->size >= total) {
            if (best == NULL || cur->size < best->size) {
                best = cur;
                best_off = off;
            }
        }
        if (cur->next == SIZE_T_MAX) break;
        off = cur->next;
        cur = get_header(ptr_of(off));
    }

    if (best == NULL) return NULL;

    uint64_t rem = best->size - total;
    if (rem >= HEADER_SIZE) {
        header_t *new_free = get_header(ptr_of(best_off + total));
        set_header(new_free, rem, best->next, 1);
        set_header(best, total, best_off + total, 0);
    } else {
        set_header(best, best->size, best->next, 0);
    }
    return get_payload(ptr_of(best_off));
}

void arena_free(void *p) {
    if (p == NULL || base == NULL) return;
    uint8_t *raw = (uint8_t *)p - HEADER_SIZE;
    header_t *h = get_header(raw);
    if (!h->free) {
        h->free = 1;
        coalesce_next(h);
        coalesce_prev(h);
    }
}

void *arena_realloc(void *p, size_t n) {
    if (base == NULL) return NULL;
    if (p == NULL) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    uint8_t *raw = (uint8_t *)p - HEADER_SIZE;
    header_t *h = get_header(raw);
    if (!h->free) {
        size_t old_payload = h->size - HEADER_SIZE;
        size_t new_total = ALIGN_UP(n + HEADER_SIZE);

        if (new_total <= h->size) {
            return p;
        }

        uint64_t next_off = h->next;
        if (next_off != SIZE_T_MAX) {
            header_t *next = get_header(ptr_of(next_off));
            if (next->free && (h->size + next->size) >= new_total) {
                size_t grow = new_total - h->size;
                header_t *new_next = get_header(ptr_of(next_off + grow));
                set_header(new_next, next->size - grow, next->next, 1);
                set_header(h, h->size + grow, next_off + grow, 0);
                return p;
            }
        }

        void *new_p = arena_alloc(n);
        if (new_p == NULL) return NULL;
        size_t copy = old_payload < n ? old_payload : n;
        memcpy(new_p, p, copy);
        arena_free(p);
        return new_p;
    }
    return NULL;
}