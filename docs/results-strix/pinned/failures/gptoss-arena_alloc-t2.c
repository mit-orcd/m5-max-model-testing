#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

#define ALIGNMENT alignof(max_align_t)
#define ALIGN_UP(x) (((x) + (ALIGNMENT-1)) & ~(ALIGNMENT-1))

typedef struct block {
    size_t size;          // lower bit: 1 = free, 0 = allocated
    struct block *next;   // only valid for free blocks
} block;

static block *free_list = NULL;
static void *arena_start = NULL;
static size_t arena_size = 0;

/* Helper macros */
static inline size_t blk_size(block *b) { return b->size & ~(size_t)1; }
static inline int blk_is_free(block *b) { return b->size & 1; }
static inline void blk_set_free(block *b) { b->size |= 1; }
static inline void blk_set_alloc(block *b) { b->size &= ~(size_t)1; }

/* Find the block preceding 'b' in memory (may be NULL) */
static block *prev_block(block *b) {
    block *cur = (block *)arena_start;
    block *prev = NULL;
    while (cur && cur < b) {
        prev = cur;
        cur = (block *)((char *)cur + ALIGN_UP(blk_size(cur)) + sizeof(block));
    }
    return prev;
}

/* Find the block following 'b' in memory (may be NULL) */
static block *next_block(block *b) {
    block *next = (block *)((char *)b + ALIGN_UP(blk_size(b)) + sizeof(block));
    if (next >= (block *)((char *)arena_start + arena_size))
        return NULL;
    return next;
}

/* Insert a free block into the free list sorted by address */
static void insert_free(block *b) {
    block **pp = &free_list;
    while (*pp && *pp < b) pp = &(*pp)->next;
    b->next = *pp;
    *pp = b;
}

/* Remove a free block from the free list */
static void remove_free(block *b) {
    block **pp = &free_list;
    while (*pp && *pp != b) pp = &(*pp)->next;
    if (*pp) *pp = b->next;
}

/* Merge block 'b' with its next free neighbor if possible */
static void merge_next(block *b) {
    block *n = next_block(b);
    if (n && blk_is_free(n)) {
        remove_free(n);
        b->size = blk_size(b) + sizeof(block) + blk_size(n);
        blk_set_free(b);
    }
}

/* Merge block 'b' with its previous free neighbor if possible */
static void merge_prev(block *b) {
    block *p = prev_block(b);
    if (p && blk_is_free(p)) {
        remove_free(p);
        p->size = blk_size(p) + sizeof(block) + blk_size(b);
        blk_set_free(p);
        b = p;
    }
}

void arena_init(void *buf, size_t size) {
    arena_start = buf;
    arena_size = size;
    free_list = NULL;

    /* Align start */
    uintptr_t start = (uintptr_t)buf;
    uintptr_t aligned = ALIGN_UP(start);
    size_t offset = aligned - start;
    if (offset + sizeof(block) > size) return; /* not enough space */

    block *b = (block *)aligned;
    b->size = size - offset - sizeof(block);
    blk_set_free(b);
    b->next = NULL;
    free_list = b;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t asize = ALIGN_UP(n);
    size_t total_needed = asize + sizeof(block);

    block *prev = NULL;
    block *cur = free_list;
    while (cur) {
        size_t cur_size = blk_size(cur);
        if (cur_size >= total_needed) {
            /* Found a block */
            if (cur_size >= total_needed + sizeof(block) + ALIGNMENT) {
                /* Split */
                block *next = (block *)((char *)cur + sizeof(block) + asize);
                next->size = cur_size - asize - sizeof(block);
                blk_set_free(next);
                next->next = cur->next;
                cur->size = asize;
                blk_set_alloc(cur);
                if (prev) prev->next = next;
                else free_list = next;
            } else {
                /* Allocate whole block */
                remove_free(cur);
                blk_set_alloc(cur);
            }
            return (void *)((char *)cur + sizeof(block));
        }
        prev = cur;
        cur = cur->next;
    }
    return NULL; /* no suitable block */
}

void arena_free(void *p) {
    if (!p) return;
    block *b = (block *)((char *)p - sizeof(block));
    blk_set_free(b);
    insert_free(b);
    merge_next(b);
    merge_prev(b);
}

void *arena_realloc(void *p, size_t n) {
    if (p == NULL) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }

    block *b = (block *)((char *)p - sizeof(block));
    size_t old_size = blk_size(b);
    size_t asize = ALIGN_UP(n);
    if (asize <= old_size) return p; /* shrink not handled */

    /* Try to grow into next free block */
    block *nxt = next_block(b);
    if (nxt && blk_is_free(nxt)) {
        size_t combined = old_size + sizeof(block) + blk_size(nxt);
        if (combined >= asize) {
            /* Merge */
            remove_free(nxt);
            b->size = combined;
            blk_set_alloc(b);
            return p;
        }
    }

    /* Allocate new block */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    memcpy(newp, p, old_size < asize ? old_size : asize);
    arena_free(p);
    return newp;
}