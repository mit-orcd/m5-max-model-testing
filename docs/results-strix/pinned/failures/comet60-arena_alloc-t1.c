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
    uint64_t next;   /* offset of next block, or 0 if last */
    uint64_t prev;   /* offset of previous block, or 0 if first */
    uint8_t free;    /* 1 if free, 0 if allocated */
} header_t;

static void *buf_base;
static size_t buf_size;
static uint64_t first_offset;

static uint64_t offset_of(void *p) {
    return (uint64_t)((uint8_t *)p - (uint8_t *)buf_base);
}

static void *ptr_of(uint64_t off) {
    return (void *)((uint8_t *)buf_base + off);
}

static void set_header(uint64_t off, uint64_t size, uint64_t next, uint64_t prev, uint8_t free) {
    header_t *h = ptr_of(off);
    h->size = size;
    h->next = next;
    h->prev = prev;
    h->free = free;
}

static header_t *get_header(uint64_t off) {
    return ptr_of(off);
}

static void unlink(uint64_t off) {
    header_t *h = get_header(off);
    uint64_t prev = h->prev;
    uint64_t next = h->next;
    if (prev) {
        get_header(prev)->next = next;
    } else {
        first_offset = next;
    }
    if (next) {
        get_header(next)->prev = prev;
    }
}

static void link_after(uint64_t prev_off, uint64_t off) {
    header_t *h = get_header(off);
    header_t *ph = get_header(prev_off);
    h->prev = prev_off;
    h->next = ph->next;
    if (ph->next) {
        get_header(ph->next)->prev = off;
    }
    ph->next = off;
}

static void link_first(uint64_t off) {
    header_t *h = get_header(off);
    h->prev = 0;
    h->next = first_offset;
    if (first_offset) {
        get_header(first_offset)->prev = off;
    }
    first_offset = off;
}

void arena_init(void *buf, size_t size) {
    buf_base = buf;
    buf_size = size;
    if (size < HEADER_SIZE) {
        first_offset = 0;
        return;
    }
    uint64_t usable = size - HEADER_SIZE;
    set_header(0, size, 0, 0, 1);
    first_offset = 0;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t total = HEADER_SIZE + ALIGN_UP(n);
    if (total > buf_size) return NULL;

    uint64_t best_off = 0;
    uint64_t best_size = 0;
    uint64_t cur = first_offset;
    while (cur) {
        header_t *h = get_header(cur);
        if (h->free && h->size >= total) {
            if (!best_off || h->size < best_size) {
                best_off = cur;
                best_size = h->size;
            }
        }
        cur = h->next;
    }

    if (!best_off) return NULL;

    header_t *h = get_header(best_off);
    uint64_t rem = h->size - total;

    if (rem >= HEADER_SIZE + 1) {
        /* split */
        uint64_t next_off = h->next;
        uint64_t prev_off = h->prev;

        /* mark allocated part */
        set_header(best_off, total, 0, prev_off, 0);
        if (prev_off) get_header(prev_off)->next = best_off;
        else first_offset = best_off;

        /* create free remainder */
        uint64_t rem_off = best_off + total;
        set_header(rem_off, rem, next_off, best_off, 0);
        if (next_off) get_header(next_off)->prev = rem_off;
        get_header(rem_off)->next = next_off; /* already set */
        /* link rem into list */
        header_t *rh = get_header(rem_off);
        rh->prev = best_off;
        rh->next = next_off;
        if (next_off) get_header(next_off)->prev = rem_off;
    } else {
        /* use whole block */
        h->free = 0;
        h->next = 0;
        h->prev = 0;
        if (h->prev) get_header(h->prev)->next = best_off;
        else first_offset = best_off;
        if (h->next) get_header(h->next)->prev = best_off;
    }

    return ptr_of(best_off + HEADER_SIZE);
}

void arena_free(void *p) {
    if (!p) return;
    uint64_t off = offset_of(p) - HEADER_SIZE;
    if (off < 0 || off >= buf_size) return;
    header_t *h = get_header(off);
    if (h->free) return;
    h->free = 1;

    /* merge with next */
    uint64_t next_off = h->next;
    if (next_off) {
        header_t *nh = get_header(next_off);
        if (nh->free) {
            unlink(next_off);
            h->size += nh->size;
            h->next = nh->next;
            if (nh->next) get_header(nh->next)->prev = off;
        }
    }

    /* merge with prev */
    uint64_t prev_off = h->prev;
    if (prev_off) {
        header_t *ph = get_header(prev_off);
        if (ph->free) {
            unlink(off);
            ph->size += h->size;
            ph->next = h->next;
            if (h->next) get_header(h->next)->prev = prev_off;
        }
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    uint64_t off = offset_of(p) - HEADER_SIZE;
    if (off < 0 || off >= buf_size) return NULL;
    header_t *h = get_header(off);
    if (h->free) return NULL;

    size_t old_payload = h->size - HEADER_SIZE;
    size_t new_total = HEADER_SIZE + ALIGN_UP(n);

    if (new_total <= h->size) {
        h->size = new_total;
        return p;
    }

    size_t grow = new_total - h->size;
    uint64_t next_off = h->next;
    if (next_off) {
        header_t *nh = get_header(next_off);
        if (nh->free && nh->size >= grow) {
            uint64_t rem = nh->size - grow;
            unlink(next_off);
            h->size += grow;
            if (rem >= HEADER_SIZE + 1) {
                uint64_t rem_off = off + h->size;
                set_header(rem_off, rem, nh->next, off, 1);
                h->next = rem_off;
                get_header(rem_off)->prev = off;
                if (nh->next) get_header(nh->next)->prev = rem_off;
            } else {
                h->next = nh->next;
                if (nh->next) get_header(nh->next)->prev = off;
            }
            return p;
        }
    }

    void *q = arena_alloc(n);
    if (!q) return NULL;
    size_t copy = old_payload < n ? old_payload : n;
    memcpy(q, p, copy);
    arena_free(p);
    return q;
}