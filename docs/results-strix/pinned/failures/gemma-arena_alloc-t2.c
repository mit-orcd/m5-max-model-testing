#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>

typedef struct Block {
    size_t size;
    bool is_free;
    struct Block *next;
    struct Block *prev;
} Block;

static struct {
    void *buffer;
    size_t capacity;
    Block *head;
} arena;

static size_t align_up(size_t n) {
    return (n + alignof(max_align_t) - 1) & ~(alignof(max_align_t) - 1);
}

void arena_init(void *buf, size_t size) {
    arena.buffer = buf;
    arena.capacity = size;
    if (size < sizeof(Block)) {
        arena.head = NULL;
        return;
    }
    arena.head = (Block *)buf;
    arena.head->size = size - sizeof(Block);
    arena.head->is_free = true;
    arena.head->next = NULL;
    arena.head->prev = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t needed = align_up(n);
    Block *curr = arena.head;

    while (curr) {
        if (curr->is_free && curr->size >= needed) {
            // Can we split? Need space for a new Block header + minimum alignment
            if (curr->size >= needed + sizeof(Block) + alignof(max_align_t)) {
                Block *next_block = (Block *)((uint8_t *)curr + sizeof(Block) + needed);
                next_block->size = curr->size - needed - sizeof(Block);
                next_block->is_free = true;
                next_block->next = curr->next;
                next_block->prev = curr;
                if (curr->next) curr->next->prev = next_block;
                curr->next = next_block;
                curr->size = needed;
            }
            curr->is_free = false;
            return (void *)((uint8_t *)curr + sizeof(Block));
        }
        curr = curr->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    Block *curr = (Block *)((uint8_t *)p - sizeof(Block));
    curr->is_free = true;

    // Merge with next
    if (curr->next && curr->next->is_free) {
        curr->size += sizeof(Block) + curr->next->size;
        curr->next = curr->next->next;
        if (curr->next) curr->next->prev = curr;
    }
    // Merge with prev
    if (curr->prev && curr->prev->is_free) {
        curr->prev->size += sizeof(Block) + curr->size;
        curr->prev->next = curr->next;
        if (curr->next) curr->next->prev = curr->prev;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    Block *curr = (Block *)((uint8_t *)p - sizeof(Block));
    size_t needed = align_up(n);

    if (curr->size >= needed) {
        // Check if we can grow into the next block
        if (curr->next && curr->next->is_free && (curr->size + sizeof(Block) + curr->next->size) >= needed) {
            curr->size += sizeof(Block) + curr->next->size;
            curr->next = curr->next->next;
            if (curr->next) curr->next->prev = curr;
        }
        return p;
    }

    // Cannot grow in place, must move
    void *new_p = arena_alloc(n);
    if (new_p) {
        size_t copy_size = curr->size < n ? curr->size : n;
        memcpy(new_p, p, copy_size);
        arena_free(p);
    }
    return new_p;
}