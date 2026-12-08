#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ALIGNMENT _Alignof(max_align_t)
#define ALIGN_UP(x) (((x) + (ALIGNMENT - 1)) & ~(ALIGNMENT - 1))

typedef struct Block {
    size_t size;      /* total bytes of this block, including header */
    int free;
    struct Block *next;
    struct Block *prev;
} Block;

static Block *head = NULL;
static uint8_t *base = NULL;
static size_t total_size = 0;

static Block *block_from_ptr(void *p) {
    return (Block *)((uint8_t *)p - offsetof(Block, size));
}

void arena_init(void *buf, size_t size) {
    base = (uint8_t *)buf;
    total_size = size;
    head = (Block *)buf;
    head->size = size;
    head->free = 1;
    head->next = NULL;
    head->prev = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t total = ALIGN_UP(sizeof(Block) + n);
    Block *cur = head;
    while (cur) {
        if (cur->free && cur->size >= total) {
            size_t remainder = cur->size - total;
            if (remainder >= ALIGN_UP(sizeof(Block))) {
                Block *next = (Block *)((uint8_t *)cur + total);
                next->size = remainder;
                next->free = 1;
                next->next = cur->next;
                next->prev = cur;
                if (cur->next) cur->next->prev = next;
                cur->next = next;
                cur->size = total;
            }
            cur->free = 0;
            return (void *)((uint8_t *)cur + offsetof(Block, size));
        }
        cur = cur->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    Block *b = block_from_ptr(p);
    b->free = 1;
    if (b->next && b->next->free) {
        b->size += b->next->size;
        b->next = b->next->next;
        if (b->next) b->next->prev = b;
    }
    if (b->prev && b->prev->free) {
        b->prev->size += b->size;
        b->prev->next = b->next;
        if (b->next) b->next->prev = b->prev;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }
    Block *b = block_from_ptr(p);
    size_t old_data = b->size - offsetof(Block, size);
    size_t total = ALIGN_UP(sizeof(Block) + n);
    if (b->size >= total) return p;
    if (b->next && b->next->free && (b->size + b->next->size) >= total) {
        size_t combined = b->size + b->next->size;
        Block *next_next = b->next->next;
        b->size = combined;
        b->next = next_next;
        if (next_next) next_next->prev = b;
        size_t remainder = b->size - total;
        if (remainder >= ALIGN_UP(sizeof(Block))) {
            Block *new_next = (Block *)((uint8_t *)b + total);
            new_next->size = remainder;
            new_next->free = 1;
            new_next->next = b->next;
            new_next->prev = b;
            if (b->next) b->next->prev = new_next;
            b->next = new_next;
            b->size = total;
        }
        return p;
    }
    void *new_p = arena_alloc(n);
    if (!new_p) return NULL;
    memcpy(new_p, p, old_data < n ? old_data : n);
    arena_free(p);
    return new_p;
}