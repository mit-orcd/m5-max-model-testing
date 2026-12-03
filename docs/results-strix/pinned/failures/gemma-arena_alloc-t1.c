#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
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
} arena_state;

static uintptr_t align_up(uintptr_t addr, size_t align) {
    return (addr + (align - 1)) & ~(align - 1);
}

void arena_init(void *buf, size_t size) {
    arena_state.buffer = buf;
    arena_state.capacity = size;
    if (size < sizeof(Block) + sizeof(max_align_t)) {
        arena_state.head = NULL;
        return;
    }
    arena_state.head = (Block *)buf;
    arena_state.head->size = size - sizeof(Block);
    arena_state.head->is_free = true;
    arena_state.head->next = NULL;
    arena_state.head->prev = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;

    size_t needed_size = n + sizeof(max_align_t);
    Block *curr = arena_state.head;

    while (curr) {
        if (curr->is_free) {
            uintptr_t data_ptr = (uintptr_t)curr + sizeof(Block);
            uintptr_t aligned_ptr = align_up(data_ptr, _Alignof(max_align_t));
            size_t padding = aligned_ptr - data_ptr;
            size_t total_needed = n + padding;

            if (curr->size >= total_needed) {
                // Split block if there is enough space for a new header + alignment
                size_t remaining = curr->size - total_needed;
                if (remaining >= sizeof(Block) + sizeof(max_align_t)) {
                    Block *next_block = (Block *)((uint8_t *)curr + sizeof(Block) + total_needed);
                    next_block->size = remaining;
                    next_block->is_free = true;
                    next_block->next = curr->next;
                    next_block->prev = curr;
                    if (curr->next) curr->next->prev = next_block;
                    curr->next = next_block;
                    curr->size = total_needed;
                }
                curr->is_free = false;
                return (void *)aligned_ptr;
            }
        }
        curr = curr->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;

    // Find the block header by scanning from head (since p is aligned, 
    // we must find the block where p falls within [header + sizeof(Block), header + size])
    Block *curr = arena_state.head;
    while (curr) {
        uintptr_t start = (uintptr_t)curr + sizeof(Block);
        uintptr_t end = start + curr->size;
        if ((uintptr_t)p >= start && (uintptr_t)p < end) {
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
            return;
        }
        curr = curr->next;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    Block *curr = arena_state.head;
    while (curr) {
        uintptr_t start = (uintptr_t)curr + sizeof(Block);
        uintptr_t end = start + curr->size;
        if ((uintptr_t)p >= start && (uintptr_t)p < end) {
            // Calculate actual usable size (accounting for alignment padding)
            size_t padding = (uintptr_t)p - start;
            size_t current_usable = curr->size - padding;

            if (n <= current_usable) return p;

            // Try to grow into next block
            if (curr->next && curr->next->is_free) {
                size_t needed_from_next = n - current_usable + sizeof(Block);
                if (curr->next->size >= needed_from_next) {
                    // Check if the next block's data is also aligned for the new size
                    // For simplicity in this fixed-buffer impl, we check if we can absorb it
                    curr->size += sizeof(Block) + curr->next->size;
                    curr->next = curr->next->next;
                    if (curr->next) curr->next->prev = curr;
                    
                    // After merging, check if the new size satisfies n
                    if (curr->size - padding >= n) return p;
                }
            }

            // If cannot grow, allocate new and copy
            void *new_p = arena_alloc(n);
            if (!new_p) return NULL;
            memcpy(new_p, p, current_usable < n ? current_usable : n);
            arena_free(p);
            return new_p;
        }
        curr = curr->next;
    }
    return NULL;
}