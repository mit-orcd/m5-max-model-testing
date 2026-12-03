#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

struct block {
    size_t size;          /* lowest bit = 1 if free, rest is size */
    struct block *next;   /* valid only if free */
};

static void *arena_start = NULL;
static size_t arena_size = 0;
static struct block *free_list = NULL;
static void *arena_end = NULL;

#define ALIGN_UP(x, a)   (((x) + ((a)-1)) & ~((a)-1))
#define IS_FREE(b)      ((b)->size & 1)
#define GET_SIZE(b)     ((b)->size & ~(size_t)1)

static void remove_from_free_list(struct block *b)
{
    struct block **pp = &free_list;
    while (*pp && *pp != b) {
        pp = &(*pp)->next;
    }
    if (*pp == b) {
        *pp = b->next;
    }
}

static void insert_into_free_list(struct block *b)
{
    struct block **pp = &free_list;
    while (*pp && *pp < b) {
        pp = &(*pp)->next;
    }
    b->next = *pp;
    *pp = b;
}

void arena_init(void *buf, size_t size)
{
    uintptr_t ptr = (uintptr_t)buf;
    size_t align = alignof(max_align_t);
    size_t offset = ALIGN_UP(ptr, align) - ptr;
    if (offset > size) {
        arena_start = NULL;
        arena_size = 0;
        free_list = NULL;
        arena_end = NULL;
        return;
    }
    arena_start = (void *)(ptr + offset);
    arena_size = size - offset;
    arena_end = (void *)((char *)arena_start + arena_size);

    struct block *b = (struct block *)arena_start;
    b->size = arena_size;          /* free flag cleared */
    b->next = NULL;
    free_list = b;
}

void *arena_alloc(size_t n)
{
    if (n == 0) return NULL;
    size_t align = alignof(max_align_t);
    size_t req = ALIGN_UP(n, align);
    size_t total = req + sizeof(struct block);

    struct block *prev = NULL;
    struct block *cur = free_list;
    while (cur) {
        size_t sz = GET_SIZE(cur);
        if (sz >= total) {
            /* allocate from cur */
            if (sz == total) {
                /* exact fit */
                if (prev) prev->next = cur->next;
                else free_list = cur->next;
                cur->size = total; /* clear free flag */
                return (void *)(cur + 1);
            } else {
                /* split */
                struct block *next = (struct block *)((char *)cur + total);
                next->size = sz - total;
                next->next = cur->next;
                if (prev) prev->next = next;
                else free_list = next;
                cur->size = total; /* clear free flag */
                return (void *)(cur + 1);
            }
        }
        prev = cur;
        cur = cur->next;
    }
    return NULL; /* no space */
}

void arena_free(void *p)
{
    if (!p) return;
    struct block *b = (struct block *)p - 1;
    b->size |= 1; /* mark free */

    /* merge with next if free */
    struct block *next = (struct block *)((char *)b + GET_SIZE(b));
    if ((void *)next < arena_end && IS_FREE(next)) {
        remove_from_free_list(next);
        b->size += GET_SIZE(next);
    }

    /* merge with previous if free */
    struct block *prev = NULL;
    struct block *cur = (struct block *)arena_start;
    while ((void *)cur < (void *)b) {
        prev = cur;
        cur = (struct block *)((char *)cur + GET_SIZE(cur));
    }
    if (prev && IS_FREE(prev) && (void *)prev + GET_SIZE(prev) == (void *)b) {
        remove_from_free_list(b);
        prev->size += GET_SIZE(b);
        b = prev;
    }

    insert_into_free_list(b);
}

void *arena_realloc(void *p, size_t n)
{
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    struct block *b = (struct block *)p - 1;
    size_t old_size = GET_SIZE(b);
    size_t align = alignof(max_align_t);
    size_t req = ALIGN_UP(n, align);
    size_t total_new = req + sizeof(struct block);

    if (total_new <= old_size) {
        /* shrink in place, optionally split */
        if (old_size - total_new >= sizeof(struct block) + 8) {
            struct block *new_free = (struct block *)((char *)b + total_new);
            new_free->size = old_size - total_new;
            new_free->next = NULL;
            insert_into_free_list(new_free);
            b->size = total_new;
        }
        return p;
    }

    /* try to grow into next free block */
    struct block *next = (struct block *)((char *)b + old_size);
    if ((void *)next < arena_end && IS_FREE(next) &&
        old_size + GET_SIZE(next) >= total_new) {
        remove_from_free_list(next);
        b->size += GET_SIZE(next);
        if (b->size > total_new) {
            struct block *new_free = (struct block *)((char *)b + total_new);
            new_free->size = b->size - total_new;
            new_free->next = NULL;
            insert_into_free_list(new_free);
            b->size = total_new;
        }
        return p;
    }

    /* allocate new block */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    size_t copy_size = old_size < total_new ? old_size : total_new;
    memcpy(newp, p, copy_size - sizeof(struct block));
    arena_free(p);
    return newp;
}