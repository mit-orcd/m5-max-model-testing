#include <stddef.h>
#include <stdint.h>
#include <limits.h>

#define ALIGNMENT _Alignof(max_align_t)
#define ALIGN_UP(x)   (((x) + ALIGNMENT - 1) & ~(ALIGNMENT - 1))

typedef struct block {
    size_t size;          /* size of block including header, LSB = 1 if free */
    struct block *next;   /* next block in the arena */
} block_t;

static block_t *arena_first = NULL;

/* Helpers */
static inline int block_is_free(block_t *b) {
    return b->size & 1;
}
static inline void block_set_free(block_t *b, int free) {
    if (free) b->size |= 1;
    else b->size &= ~((size_t)1);
}
static inline size_t block_payload_size(block_t *b) {
    return b->size - sizeof(block_t);
}
static inline size_t block_total_size(block_t *b) {
    return b->size;
}
static inline block_t* block_next(block_t *b) {
    return b->next;
}
static inline block_t* block_prev(block_t *b) {
    block_t *cur = arena_first;
    if (cur == b) return NULL;
    while (cur && cur->next != b) cur = cur->next;
    return cur;
}

/* Public API */
void arena_init(void *buf, size_t size) {
    if (size < sizeof(block_t)) return;
    arena_first = (block_t *)buf;
    arena_first->size = size | 1;          /* mark free */
    arena_first->next = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t payload = ALIGN_UP(n);
    size_t total_needed = payload + sizeof(block_t);
    block_t *prev = NULL;
    block_t *cur = arena_first;

    while (cur) {
        if (block_is_free(cur) && cur->size >= total_needed) {
            /* Split if large enough */
            if (cur->size >= total_needed + sizeof(block_t) + ALIGNMENT) {
                block_t *next = (block_t *)((char *)cur + total_needed);
                next->size = cur->size - total_needed;
                next->next = cur->next;
                next->size |= 1; /* free */
                cur->size = total_needed;
                cur->next = next;
            }
            block_set_free(cur, 0);
            return (void *)((char *)cur + sizeof(block_t));
        }
        prev = cur;
        cur = cur->next;
    }
    return NULL; /* not found */
}

void arena_free(void *p) {
    if (!p) return;
    block_t *b = (block_t *)((char *)p - sizeof(block_t));
    block_set_free(b, 1);

    /* Coalesce with next */
    if (b->next && block_is_free(b->next)) {
        block_t *nxt = b->next;
        b->size += nxt->size;
        b->next = nxt->next;
    }

    /* Coalesce with previous */
    block_t *prev = block_prev(b);
    if (prev && block_is_free(prev)) {
        prev->size += b->size;
        prev->next = b->next;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }

    block_t *b = (block_t *)((char *)p - sizeof(block_t));
    size_t old_payload = block_payload_size(b);
    size_t new_payload = ALIGN_UP(n);
    size_t new_total = new_payload + sizeof(block_t);

    if (new_total <= b->size) {
        /* shrink if too big */
        if (b->size >= new_total + sizeof(block_t) + ALIGNMENT) {
            block_t *next = (block_t *)((char *)b + new_total);
            next->size = b->size - new_total;
            next->next = b->next;
            next->size |= 1; /* free */
            b->size = new_total;
            b->next = next;
        }
        return p;
    }

    /* Try to grow into next free block */
    block_t *next = b->next;
    if (next && block_is_free(next) &&
        b->size + next->size >= new_total) {
        /* Merge */
        b->size += next->size;
        b->next = next->next;
        /* Split if still larger */
        if (b->size >= new_total + sizeof(block_t) + ALIGNMENT) {
            block_t *newfree = (block_t *)((char *)b + new_total);
            newfree->size = b->size - new_total;
            newfree->next = b->next;
            newfree->size |= 1;
            b->size = new_total;
            b->next = newfree;
        }
        return p;
    }

    /* Allocate new block */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    size_t to_copy = old_payload < new_payload ? old_payload : new_payload;
    for (size_t i = 0; i < to_copy; ++i)
        ((char *)newp)[i] = ((char *)p)[i];
    arena_free(p);
    return newp;
}