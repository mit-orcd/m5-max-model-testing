#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ALIGN _Alignof(max_align_t)
#define ALIGN_MASK (ALIGN - 1)
#define ALIGN_UP(x) (((x) + ALIGN_MASK) & ~ALIGN_MASK)
#define ALIGN_DOWN(x) ((x) & ~ALIGN_MASK)

#define HEADER_SIZE ALIGN_UP(sizeof(uint64_t))
#define MIN_BLOCK_SIZE (HEADER_SIZE + ALIGN)

typedef struct {
    uint64_t size;   /* total size of this block, including header */
    uint64_t next;   /* offset of next block, or SIZE_T_MAX if last */
    uint64_t prev;   /* offset of previous block, or SIZE_T_MAX if first */
    uint8_t free;    /* 1 if free, 0 if allocated */
} header_t;

static void *arena_base = NULL;
static size_t arena_size = SIZE_T_MAX;

static uint64_t offset_of(void *p) {
    return (uint64_t)((uint8_t *)p - (uint8_t *)arena_base);
}

static void *ptr_at(uint64_t off) {
    return (void *)((uint8_t *)arena_base + off);
}

static header_t *hdr_at(uint64_t off) {
    return (header_t *)ptr_at(off);
}

static void set_link(header_t *h, uint64_t prev, uint64_t next) {
    h->prev = prev;
    h->next = next;
}

static void unlink(header_t *h) {
    uint64_t prev = h->prev;
    uint64_t next = h->next;
    if (prev != SIZE_T_MAX) {
        hdr_at(prev)->next = next;
    }
    if (next != SIZE_T_MAX) {
        hdr_at(next)->prev = prev;
    }
}

static void insert_after(header_t *h, header_t *n) {
    uint64_t cur = offset_of(h);
    uint64_t nxt = h->next;
    set_link(n, cur, nxt);
    if (nxt != SIZE_T_MAX) {
        hdr_at(nxt)->prev = cur;
    }
    h->next = offset_of(n);
}

static void *arena_alloc(size_t n) {
    if (n == 0 || arena_base == NULL) return NULL;

    size_t total = ALIGN_UP(n + HEADER_SIZE);
    if (total < MIN_BLOCK_SIZE) total = MIN_BLOCK_SIZE;

    uint64_t cur = 0;
    while (cur < arena_size) {
        header_t *h = hdr_at(cur);
        if (h->free && h->size >= total) {
            uint64_t rem = h->size - total;
            if (rem >= MIN_BLOCK_SIZE) {
                header_t *r = hdr_at(cur + total);
                r->size = rem;
                r->free = 1;
                set_link(r, cur, h->next);
                if (h->next != SIZE_T_MAX) hdr_at(h->next)->prev = cur + total;
                h->next = cur + total;
            }
            h->size = total;
            h->free = 0;
            return ptr_at(cur + HEADER_SIZE);
        }
        cur += h->size;
    }
    return NULL;
}

void arena_init(void *buf, size_t size) {
    if (buf == NULL || size < MIN_BLOCK_SIZE) {
        arena_base = NULL;
        arena_size = 0;
        return;
    }
    arena_base = buf;
    arena_size = size;
    header_t *h = hdr_at(0);
    h->size = size;
    h->free = 1;
    set_link(h, SIZE_T_MAX, SIZE_T_MAX);
}

void arena_free(void *p) {
    if (p == NULL || arena_base == NULL) return;
    uint64_t off = offset_of(p) - HEADER_SIZE;
    if (off < 0 || off >= arena_size) return;
    header_t *h = hdr_at(off);
    if (h->free) return;

    h->free = 1;

    /* merge with previous */
    if (h->prev != SIZE_T_MAX) {
        header_t *ph = hdr_at(h->prev);
        if (ph->free) {
            unlink(h);
            ph->size += h->size;
            h = ph;
            off = h->prev;
        }
    }

    /* merge with next */
    if (h->next != SIZE_T_MAX) {
        header_t *nh = hdr_at(h->next);
        if (nh->free) {
            unlink(nh);
            h->size += nh->size;
        }
    }
}

void *arena_realloc(void *p, size_t n) {
    if (arena_base == NULL) return NULL;
    if (p == NULL) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    uint64_t off = offset_of(p) - HEADER_SIZE;
    if (off < 0 || off >= arena_size) return NULL;
    header_t *h = hdr_at(off);
    if (h->free) return NULL;

    size_t old_payload = h->size - HEADER_SIZE;
    size_t copy = n < old_payload ? n : old_payload;

    size_t total = ALIGN_UP(n + HEADER_SIZE);
    if (total < MIN_BLOCK_SIZE) total = MIN_BLOCK_SIZE;

    if (h->size >= total) {
        /* shrink in place, return leftover to free list if large enough */
        uint64_t rem = h->size - total;
        if (rem >= MIN_BLOCK_SIZE) {
            header_t *r = hdr_at(off + total);
            r->size = rem;
            r->free = 1;
            set_link(r, off, h->next);
            if (h->next != SIZE_T_MAX) hdr_at(h->next)->prev = off + total;
            h->next = off + total;
        }
        h->size = total;
        return p;
    }

    /* try to grow into next free block */
    if (h->next != SIZE_T_MAX) {
        header_t *nh = hdr_at(h->next);
        if (nh->free && h->size + nh->size >= total) {
            unlink(nh);
            h->size += nh->size;
            return p;
        }
    }

    /* otherwise allocate elsewhere and move */
    void *q = arena_alloc(n);
    if (q == NULL) return NULL;
    memcpy(q, p, copy);
    arena_free(p);
    return q;
}