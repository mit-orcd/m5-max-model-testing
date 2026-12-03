#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

typedef struct block_header {
    size_t size;           // size of the block excluding header (0 if free)
    struct block_header *next_free;  // next free block in free list (NULL if last)
    struct block_header *prev_free;  // prev free block in free list (NULL if first)
} block_header_t;

static void *arena_buffer = NULL;
static size_t arena_size = 0;
static block_header_t *free_list_head = NULL;

#define ALIGN_UP(x, a) (((x) + (a) - 1) & ~((a) - 1))
#define HEADER_SIZE ALIGN_UP(sizeof(block_header_t), _Alignof(max_align_t))

void arena_init(void *buf, size_t size) {
    arena_buffer = buf;
    arena_size = size;
    free_list_head = NULL;

    if (size < HEADER_SIZE) {
        return;
    }

    // Create one big free block at the beginning
    block_header_t *block = (block_header_t *)buf;
    block->size = 0; // mark as free
    block->next_free = NULL;
    block->prev_free = NULL;
    free_list_head = block;
}

void *arena_alloc(size_t n) {
    if (n == 0) {
        return NULL;
    }

    // Align requested size
    size_t aligned_n = ALIGN_UP(n, _Alignof(max_align_t));

    // Search free list for first fit
    block_header_t *prev = NULL;
    block_header_t *block = free_list_head;
    while (block != NULL) {
        if (block->size == 0) { // free block
            size_t block_size = ((char *)block + HEADER_SIZE + block->size) - (char *)block;
            // Actually, we need to compute usable space: block_size = total block size - HEADER_SIZE
            // But we store size as payload size, so total block size = HEADER_SIZE + block->size
            // We need to check if block->size >= aligned_n
            if (block->size >= aligned_n) {
                // Found a suitable block
                size_t remaining = block->size - aligned_n;
                if (remaining >= HEADER_SIZE + _Alignof(max_align_t)) {
                    // Split the block
                    block_header_t *new_block = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
                    new_block->size = 0; // free
                    new_block->next_free = block->next_free;
                    new_block->prev_free = block->prev_free;
                    if (block->next_free) {
                        block->next_free->prev_free = new_block;
                    }
                    if (block->prev_free) {
                        block->prev_free->next_free = new_block;
                    } else {
                        free_list_head = new_block;
                    }
                    block->size = aligned_n;
                } else {
                    // Use entire block
                    if (block->prev_free) {
                        block->prev_free->next_free = block->next_free;
                    } else {
                        free_list_head = block->next_free;
                    }
                    if (block->next_free) {
                        block->next_free->prev_free = block->prev_free;
                    }
                }
                return (char *)block + HEADER_SIZE;
            }
        }
        prev = block;
        block = block->next_free;
    }

    return NULL;
}

void arena_free(void *p) {
    if (p == NULL) {
        return;
    }

    block_header_t *block = (block_header_t *)((char *)p - HEADER_SIZE);
    block->size = 0; // mark as free

    // Insert into free list (at head for simplicity)
    block->next_free = free_list_head;
    block->prev_free = NULL;
    if (free_list_head) {
        free_list_head->prev_free = block;
    }
    free_list_head = block;

    // Coalesce with next block if free
    block_header_t *next = (block_header_t *)((char *)block + HEADER_SIZE + block->size);
    if ((char *)next < (char *)arena_buffer + arena_size && 
        (char *)next + HEADER_SIZE <= (char *)arena_buffer + arena_size &&
        next->size == 0) {
        // Merge with next
        block->size += HEADER_SIZE + next->size;
        block->next_free = next->next_free;
        if (next->next_free) {
            next->next_free->prev_free = block;
        }
    }

    // Coalesce with previous block if free
    block_header_t *prev = block->prev_free;
    if (prev && prev->size == 0) {
        prev->size += HEADER_SIZE + block->size;
        prev->next_free = block->next_free;
        if (block->next_free) {
            block->next_free->prev_free = prev;
        }
        // Update free_list_head if needed
        if (free_list_head == block) {
            free_list_head = prev;
        }
    }
}

void *arena_realloc(void *p, size_t n) {
    if (p == NULL) {
        return arena_alloc(n);
    }
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    block_header_t *block = (block_header_t *)((char *)p - HEADER_SIZE);
    size_t old_size = block->size;
    size_t aligned_n = ALIGN_UP(n, _Alignof(max_align_t));

    // If same or smaller and fits, just return
    if (old_size >= aligned_n) {
        return p;
    }

    // Try to grow into next block if it's free and large enough
    block_header_t *next = (block_header_t *)((char *)block + HEADER_SIZE + block->size);
    if ((char *)next < (char *)arena_buffer + arena_size &&
        (char *)next + HEADER_SIZE <= (char *)arena_buffer + arena_size &&
        next->size == 0) {
        size_t combined_size = block->size + HEADER_SIZE + next->size;
        if (combined_size >= aligned_n) {
            // Merge with next block
            size_t remaining = combined_size - aligned_n;
            if (remaining >= HEADER_SIZE + _Alignof(max_align_t)) {
                // Split remaining part
                block_header_t *new_next = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
                new_next->size = 0;
                new_next->next_free = next->next_free;
                new_next->prev_free = block->prev_free;
                if (block->prev_free) {
                    block->prev_free->next_free = new_next;
                } else {
                    free_list_head = new_next;
                }
                if (next->next_free) {
                    next->next_free->prev_free = new_next;
                }
                block->size = aligned_n;
            } else {
                // Use entire combined space
                block->size = combined_size;
                if (block->prev_free) {
                    block->prev_free->next_free = next->next_free;
                } else {
                    free_list_head = next->next_free;
                }
                if (next->next_free) {
                    next->next_free->prev_free = block->prev_free;
                }
            }
            return p;
        }
    }

    // Fall back to allocating new block and copying
    void *new_p = arena_alloc(n);
    if (new_p == NULL) {
        return NULL;
    }
    memcpy(new_p, p, old_size < n ? old_size : n);
    arena_free(p);
    return new_p;
}