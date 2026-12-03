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

#define ALIGN_UP(ptr, align) (((uintptr_t)(ptr) + (align) - 1) & ~((align) - 1))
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
        if (block->size == 0) {
            // This block is free; check if it's big enough
            size_t block_total_size = (char *)block + HEADER_SIZE + block->size <= (char *)arena_buffer + arena_size ? 
                                      (char *)arena_buffer + arena_size - (char *)block : 0;
            // Recalculate block size from buffer bounds
            size_t available = (char *)arena_buffer + arena_size - (char *)block - HEADER_SIZE;
            if (available >= aligned_n) {
                // Found a suitable block
                size_t remaining = available - aligned_n;
                if (remaining >= HEADER_SIZE + 8) { // Only split if remaining is big enough
                    // Split the block
                    block_header_t *new_block = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
                    new_block->size = 0;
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
                    block->next_free = NULL;
                    block->prev_free = NULL;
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
                    block->size = aligned_n;
                    block->next_free = NULL;
                    block->prev_free = NULL;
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

    // Mark as free
    block->size = 0;
    block->next_free = NULL;
    block->prev_free = NULL;

    // Insert into free list (at head for simplicity)
    block->next_free = free_list_head;
    if (free_list_head) {
        free_list_head->prev_free = block;
    }
    free_list_head = block;

    // Coalesce with neighbors
    char *block_start = (char *)block;
    char *block_end = block_start + HEADER_SIZE + 0; // size is 0 now

    // Check next block (higher address)
    block_header_t *next = (block_header_t *)block_end;
    if ((char *)next < (char *)arena_buffer + arena_size &&
        (char *)next >= (char *)arena_buffer + HEADER_SIZE &&
        next->size == 0) {
        // Merge with next
        block->size += HEADER_SIZE + next->size;
        block->next_free = next->next_free;
        if (next->next_free) {
            next->next_free->prev_free = block;
        }
    }

    // Check previous block (lower address)
    // We need to find the previous block in memory
    // Since we don't have direct pointer, scan from arena start
    block_header_t *prev = NULL;
    char *scan = (char *)arena_buffer;
    while (scan < block_start) {
        block_header_t *cur = (block_header_t *)scan;
        size_t cur_size = cur->size == 0 ? 0 : cur->size;
        size_t cur_total = HEADER_SIZE + cur_size;
        if (cur_total == 0 || cur_total > arena_size) {
            break;
        }
        prev = cur;
        scan += cur_total;
    }

    if (prev && (char *)prev + HEADER_SIZE + prev->size == block_start && prev->size == 0) {
        // Merge with previous
        prev->size += HEADER_SIZE + block->size;
        prev->next_free = block->next_free;
        if (block->next_free) {
            block->next_free->prev_free = prev;
        }
        if (free_list_head == block) {
            free_list_head = prev;
        } else {
            // Remove block from free list
            block_header_t *cur = free_list_head;
            while (cur && cur->next_free != block) {
                cur = cur->next_free;
            }
            if (cur) {
                cur->next_free = block->next_free;
            }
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
    size_t new_size = ALIGN_UP(n, _Alignof(max_align_t));

    if (new_size <= old_size) {
        // Shrink or same size: just return p
        return p;
    }

    // Try to grow in place
    char *block_end = (char *)block + HEADER_SIZE + old_size;
    block_header_t *next = (block_header_t *)block_end;

    // Check if next block is free and large enough
    if ((char *)next < (char *)arena_buffer + arena_size &&
        (char *)next >= (char *)arena_buffer + HEADER_SIZE &&
        next->size == 0) {
        size_t available = (char *)arena_buffer + arena_size - block_end;
        if (available >= new_size - old_size) {
            // Grow into next block
            size_t needed = new_size - old_size;
            size_t remaining = available - needed;
            if (remaining >= HEADER_SIZE + 8) {
                // Split the next block
                block_header_t *new_next = (block_header_t *)(block_end + needed);
                new_next->size = 0;
                new_next->next_free = next->next_free;
                new_next->prev_free = next->prev_free;

                if (next->next_free) {
                    next->next_free->prev_free = new_next;
                }
                if (next->prev_free) {
                    next->prev_free->next_free = new_next;
                } else if (free_list_head == next) {
                    free_list_head = new_next;
                }

                block->size = new_size;
            } else {
                // Use entire next block
                block->size = old_size + HEADER_SIZE + next->size;
                if (next->prev_free) {
                    next->prev_free->next_free = next->next_free;
                } else if (free_list_head == next) {
                    free_list_head = next->next_free;
                }
                if (next->next_free) {
                    next->next_free->prev_free = next->prev_free;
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