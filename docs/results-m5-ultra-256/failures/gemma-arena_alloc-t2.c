#include <stddef.h>
#include <stddef.h>
#include <string.h>
#include <stdbool.h>

typedef struct block_header {
    size_t size;
    bool is_free;
    struct block_header *next;
    struct block_header *prev;
} block_header_t;

static struct {
    void *buf;
    size_t size;
    block_header_t *head;
} g_arena;

static size_t align_up(size_t size, size_t alignment) {
    return (size + alignment - 1) & ~(alignment - 1);
}

void arena_init(void *buf, size_t size) {
    g_arena.buf = buf;
    g_arena.size = size;
    g_arena.head = (block_header_t *)buf;
    g_arena.head->size = size - sizeof(block_header_t);
    g_arena.head->is_free = true;
    g_arena.head->next = NULL;
    g_arena.head->prev = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t required_size = align_up(n, _Alignof(max_align_t));

    block_header_t *curr = g_arena.head;
    while (curr) {
        if (curr->is_free && curr->size >= required_size) {
            // Split if there is enough space for a new header + minimum alignment
            if (curr->size >= required_size + sizeof(block_header_t) + _Alignof(max_align_t)) {
                block_header_t *next_block = (block_header_t *)((char *)curr + sizeof(block_header_t) + curr->size);
                next_block->size = curr->size - required_size - sizeof(block_header_t);
                next_block->is_free = true;
                next_block->prev = curr;
                next_block->next = curr->next;
                if (curr->next) curr->next->prev = next_block;
                curr->next = next_block;

                curr->size = required_size;
            }
            curr->is_free = false;
            return (void *)((char *)curr + sizeof(block_header_t));
        }
        curr = curr->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    block_header_t *curr = (block_header_t *)((char *)p - sizeof(block_header_t));
    curr->is_free = true;

    // Merge with next
    if (curr->next && curr->next->is_free) {
        curr->size += sizeof(block_header_t) + curr->next->size;
        curr->next = curr->next->next;
        if (curr->next) curr->next->prev = curr;
    }
    // Merge with prev
    if (curr->prev && curr->prev->is_free) {
        curr->prev->size += sizeof(block_header_t) + curr->size;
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

    block_header_t *curr = (block_header_t *)((char *)p - sizeof(block_header_t));
    size_t old_size = curr->size;
    size_t new_size = align_up(n, _Alignof(max_align_t));

    if (new_size <= old_size) {
        // Check if we can shrink and merge with next to free up space
        if (curr->next && curr->next->is_free && (old_size - new_size) >= sizeof(block_header_t) + _Alignof(max_align_t)) {
            // This is an optional optimization: if we can shrink, we could merge.
            // But per requirements, we only grow into neighbors if they are free.
        }
        return p;
    }

    // Try to grow into next block
    if (curr->next && curr->next->is_free && (old_size + sizeof(block_header_t) + curr->next->size >= new_size)) {
        size_t total_available = old_size + sizeof(block_header_t) + curr->next->size;
        if (total_available >= new_size) {
            // If we can fully absorb the next block
            size_t combined_size = old_size + sizeof(block_header_t) + curr->next->size;
            // We need to check if the combined size can still satisfy the split requirement
            // If the new size is much larger, we just take it.
            // To keep logic simple: if we can fit the new size by absorbing, do it.
            
            // We must ensure we don't leave a tiny unusable fragment
            if (combined_size - new_size < sizeof(block_header_t) + _Alignof(max_align_t)) {
                // If absorbing leaves too little, we can't split. 
                // But the requirement says: "when the block immediately after p is free and large enough it must grow"
            }
            
            // Logic: if (current_size + header + next_size) >= new_size, we can merge.
            // However, to strictly follow "return p unchanged", we absorb:
            block_header_t *next_b = curr->next;
            curr->size += sizeof(block_header_t) + next_b->size;
            curr->next = next_b->next;
            if (curr->next) curr->next->prev = curr;
            
            // If after absorbing we are still too small, we stay here.
            // If we are larger, we might want to split, but the requirement says "grow into that neighbour".
            // If we grew and now size >= new_size, we just return p.
            if (curr->size >= new_size) return p;
            // If we couldn't satisfy the new_size even after absorbing, we fall through.
        }
    }

    // If we couldn't grow, re-allocate
    void *new_p = arena_alloc(n);
    if (new_p) {
        size_t copy_size = (old_size < n) ? old_size : n;
        memcpy(new_p, p, copy_size);
        arena_free(p);
    }
    return new_p;
}