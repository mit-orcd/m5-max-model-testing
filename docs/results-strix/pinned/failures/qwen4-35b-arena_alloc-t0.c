#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ARENA_HDR  (sizeof(struct block_hdr))
#define ARENA_ALIGN (_Alignof(max_align_t))

enum { BLK_FREE = 0, BLK_USED = 1 };

struct block_hdr {
    size_t size;
    int    free;
    struct block_hdr *next;
};

static struct block_hdr *arena_head;
static char             *arena_end;

static size_t align_up(size_t n)
{
    size_t a = ARENA_ALIGN;
    return (n + a - 1) & ~(a - 1);
}

void arena_init(void *buf, size_t size)
{
    arena_end = (char *)buf + size;
    arena_head = (struct block_hdr *)buf;
    arena_head->size = size - ARENA_HDR;
    arena_head->free = BLK_FREE;
    arena_head->next = NULL;
}

static void split_block(struct block_hdr *b, size_t need)
{
    size_t rem = b->size - need;
    if (rem >= ARENA_HDR + ARENA_ALIGN) {
        struct block_hdr *nb = (struct block_hdr *)((char *)b + ARENA_HDR + need);
        nb->size = rem - ARENA_HDR;
        nb->free = BLK_FREE;
        nb->next = b->next;
        b->size = need;
        b->next = nb;
    }
}

static void merge_with_next(struct block_hdr *b)
{
    if (b->next && b->next->free) {
        b->size += ARENA_HDR + b->next->size;
        b->next = b->next->next;
    }
}

void *arena_alloc(size_t n)
{
    if (n == 0)
        return NULL;

    size_t need = align_up(n);
    if (need < n)
        return NULL;

    struct block_hdr *prev = NULL, *cur = arena_head;

    while (cur) {
        if (cur->free && cur->size >= need) {
            split_block(cur, need);
            cur->free = BLK_USED;
            return (char *)cur + ARENA_HDR;
        }
        prev = cur;
        cur = cur->next;
    }

    /* try to extend last block into remaining space */
    if (prev) {
        char *after = (char *)prev + ARENA_HDR + prev->size;
        size_t avail = (size_t)(arena_end - after);
        if (avail > 0) {
            size_t total = prev->size + avail;
            if (total >= need) {
                split_block(prev, need);
                prev->free = BLK_USED;
                return (char *)prev + ARENA_HDR;
            }
        }
    }

    return NULL;
}

void arena_free(void *p)
{
    if (!p)
        return;

    struct block_hdr *b = (struct block_hdr *)((char *)p - ARENA_HDR);
    b->free = BLK_USED;  /* mark as free (0) */
    b->free = BLK_FREE;

    /* find predecessor and merge */
    struct block_hdr *cur = arena_head;
    while (cur && cur->next != b)
        cur = cur->next;

    if (cur) {
        if (cur->free) {
            cur->size += ARENA_HDR + b->size;
            cur->next = b->next;
            b = cur;
        }
    }

    merge_with_next(b);
}

void *arena_realloc(void *p, size_t n)
{
    if (!p)
        return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    struct block_hdr *b = (struct block_hdr *)((char *)p - ARENA_HDR);
    size_t need = align_up(n);
    if (need < n)
        return NULL;

    /* already fits */
    if (b->size >= need)
        return p;

    /* try to grow into next block if it is free */
    if (b->next && b->next->free) {
        size_t total = b->size + ARENA_HDR + b->next->size;
        if (total >= need) {
            split_block(b, need);
            b->free = BLK_USED;
            return p;
        }
    }

    /* try to extend last block into remaining space */
    {
        struct block_hdr *cur = arena_head;
        while (cur->next)
            cur = cur->next;
        if (cur == b) {
            char *after = (char *)b + ARENA_HDR + b->size;
            size_t avail = (size_t)(arena_end - after);
            if (avail > 0 && b->size + avail >= need) {
                split_block(b, need);
                b->free = BLK_USED;
                return p;
            }
        }
    }

    /* allocate new, copy, free old */
    void *newp = arena_alloc(n);
    if (!newp)
        return NULL;
    memcpy(newp, p, b->size < n ? b->size : n);
    arena_free(p);
    return newp;
}