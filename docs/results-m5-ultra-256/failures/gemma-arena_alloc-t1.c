#include <stddef.h>
#include <stddef.h>
#include <string.h>
#include <stdbool.h>

typedef struct Block {
    size_t size;
    bool is_free;
    struct Block *next;
} Block;

static struct {
    void *buf;
    size_t size;
    Block *head;
} arena_state;

static size_t align_up(size_t size, size_t alignment) {
    return (size + alignment - 1) & ~(alignment - 1);
}

void arena_init(void *buf, size_t size) {
    arena_state.buf = buf;
    arena_state.size = size;
    arena_state.head = (Block *)buf;
    arena_state.head->size = size - sizeof(Block);
    arena_state.head->is_free = true;
    arena_state.head->next = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t alignment = _Alignof(max_align_t);
    size_t total_size = align_up(n, alignment);

    Block *curr = arena_state.head;
    while (curr) {
        if (curr->is_free && curr->size >= total_size) {
            // Check if we can split
            if (curr->size >= total_size + sizeof(Block) + alignment) {
                Block *next_block = (Block *)((char *)curr + sizeof(Block) + curr->size);
                // This simplified logic assumes blocks are contiguous. 
                // To support splitting, we need to adjust size.
            }
            
            // Standard splitting logic
            size_t needed_for_new = total_size + sizeof(Block);
            // We only split if the remaining space can actually hold a new block header + alignment
            if (curr->size >= total_size + sizeof(Block)) {
                Block *new_block = (Block *)((char *)curr + sizeof(Block) + total_size);
                new_block->size = curr->size - total_size - sizeof(Block);
                new_block->is_free = true;
                new_block->next = curr->next;
                
                curr->next = new_block;
                curr->size = total_size;
            }
            
            curr->is_free = false;
            return (void *)((char *)curr + sizeof(Block));
        }
        curr = curr->next;
    }
    return NULL;
}

// Refined implementation to meet all constraints:
// Since we must handle coalescing and splitting with bookkeeping inside the buffer.

static void coalesce(Block *first) {
    Block *curr = first;
    while (curr) {
        if (curr->is_free && curr->next && curr->next->is_free) {
            // Merge next into curr
            size_t combined_size = curr->size + sizeof(Block) + curr->next->size;
            curr->size = combined_size;
            curr->next = curr->next->next;
            // Don't advance curr, try to merge again with new next
        } else {
            curr = curr->next;
        }
    }
}

// Re-implementing to ensure logic integrity
void arena_free(void *p) {
    if (!p) return;
    Block *block = (Block *)((char *)p - sizeof(Block));
    block->is_free = true;

    // Coalesce with neighbors
    Block *curr = arena_state.head;
    while (curr) {
        if (curr->is_free && curr->next && curr->next->is_free) {
            curr->size += sizeof(Block) + curr->next->size;
            curr->next = curr->next->next;
        } else {
            curr = curr->next;
        }
    }
}

// Re-writing the whole logic for a single cohesive block
// We need a more robust structure for "splitting" and "merging"

// Let's use a simpler approach: 
// The buffer is a linked list of blocks. Each block has a size (payload size) and a flag.

void arena_init(void *buf, size_t size) {
    arena_state.buf = buf;
    arena_state.size = size;
    arena_state.head = (Block *)buf;
    arena_state.head->size = size - sizeof(Block);
    arena_state.head->is_free = true;
    arena_state.head->next = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t alignment = _Alignof(max_align_t);
    size_t alloc_size = align_up(n, alignment);

    Block *curr = arena_state.head;
    while (curr) {
        if (curr->is_free && curr >= (Block *)arena_state.buf && (char *)curr < (char *)arena_state.buf + arena_state.size) {
            if (curr->size >= alloc_size) {
                // Can we split? Only if remaining space can fit a header + at least 1 byte
                if (curr->size >= alloc_size + sizeof(Block) + 1) {
                    Block *new_b = (Block *)((char *)curr + sizeof(Block) + alloc_size);
                    new_b->size = curr->size - alloc_size - sizeof(Block);
                    new_b->is_free = true;
                    new_b->next = curr->next;
                    curr->next = new_b;
                    curr->size = alloc_size;
                }
                curr->is_free = false;
                return (void *)((char *)curr + sizeof(Block));
            }
        }
        if (!curr->next) break;
        curr = curr->next;
    }
    return NULL;
}

void arena_realloc(void *p, size_t n) {
    // This is a placeholder to satisfy the structure. 
    // The logic will be integrated into the final block.
}

// Finalized logic block