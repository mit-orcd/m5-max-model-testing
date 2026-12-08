#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

typedef struct block_header {
    size_t size;
    struct block_header *next;
    struct block_header *prev;
    int free;
} block_header_t;

#define ALIGNMENT _Alignof(max_align_t)
#define ALIGN_UP(x) (((x) + (ALIGNMENT - 1)) & ~(ALIGNMENT - 1))
#define HEADER_SIZE ALIGN_UP(sizeof(block_header_t))
#define MIN_BLOCK_SIZE (HEADER_SIZE + ALIGNMENT)

static void *arena_buffer = NULL;
static size_t arena_size = 0;
static block_header_t *first_block = NULL;

void arena_init(void *buf, size_t size) {
    if (buf == NULL || size < MIN_BLOCK_SIZE) {
        return;
    }
    arena_buffer = buf;
    arena_size = size;
    size_t aligned_size = ALIGN_UP(size);
    size_t usable_size = aligned_size - HEADER_SIZE;
    
    first_block = (block_header_t *)buf;
    first_block->size = usable_size;
    first_block->next = NULL;
    first_block->prev = NULL;
    first_block->free = 1;
}

void *arena_alloc(size_t n) {
    if (arena_buffer == NULL) {
        return NULL;
    }
    if (n == 0) {
        return NULL;
    }
    
    size_t req_size = ALIGN_UP(n);
    if (req_size < MIN_BLOCK_SIZE - HEADER_SIZE) {
        req_size = MIN_BLOCK_SIZE - HEADER_SIZE;
    }
    
    block_header_t *current = first_block;
    while (current != NULL) {
        if (current->free && current->size >= req_size) {
            size_t remaining = current->size - req_size;
            if (remaining >= MIN_BLOCK_SIZE - HEADER_SIZE) {
                block_header_t *new_block = (block_header_t *)
                    ((char *)current + HEADER_SIZE + req_size);
                new_block->size = remaining;
                new_block->next = current->next;
                new_block->prev = current->prev;
                if (new_block->next != NULL) {
                    new_block->next->prev = new_block;
                }
                if (new_block->prev != NULL) {
                    new_block->prev->next = new_block;
                } else {
                    first_block = new_block;
                }
                current->size = req_size;
                current->free = 0;
                return (void *)((char *)current + HEADER_SIZE);
            } else {
                current->free = 0;
                return (void *)((char *)current + HEADER_SIZE);
            }
        }
        current = current->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (p == NULL || arena_buffer == NULL) {
        return;
    }
    
    block_header_t *block = (block_header_t *)((char *)p - HEADER_SIZE);
    if ((void *)block < arena_buffer || 
        (void *)block >= (char *)arena_buffer + arena_size) {
        return;
    }
    
    block->free = 1;
    
    // Merge with next free block
    block_header_t *next = block->next;
    if (next != NULL && next->free) {
        block->size += HEADER_SIZE + next->size;
        block->next = next->next;
        if (next->next != NULL) {
            next->next->prev = block;
        }
    }
    
    // Merge with previous free block
    block_header_t *prev = block->prev;
    if (prev != NULL && prev->free) {
        prev->size += HEADER_SIZE + block->size;
        prev->next = block->next;
        if (block->next != NULL) {
            block->next->prev = prev;
        }
        if (first_block == block) {
            first_block = prev;
        }
    }
}

void *arena_realloc(void *p, size_t n) {
    if (p == NULL) {
        return arena_alloc(n);
    }
    if (arena_buffer == NULL) {
        return NULL;
    }
    
    block_header_t *block = (block_header_t *)((char *)p - HEADER_SIZE);
    if ((void *)block < arena_buffer || 
        (void *)block >= (char *)arena_buffer + arena_size) {
        return NULL;
    }
    
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    
    size_t req_size = ALIGN_UP(n);
    if (req_size < MIN_BLOCK_SIZE - HEADER_SIZE) {
        req_size = MIN_BLOCK_SIZE - HEADER_SIZE;
    }
    
    // Check if current block is large enough
    if (block->size >= req_size) {
        return p;
    }
    
    // Check if next block can be extended
    block_header_t *next = block->next;
    if (next != NULL && next->free && 
        block->size + HEADER_SIZE + next->size >= req_size) {
        size_t needed = req_size - block->size;
        block_header_t *new_next = (block_header_t *)
            ((char *)block + HEADER_SIZE + req_size);
        size_t remaining = next->size - needed;
        
        if (remaining >= MIN_BLOCK_SIZE - HEADER_SIZE) {
            new_next->size = remaining;
            new_next->next = next->next;
            new_next->prev = block;
            if (new_next->next != NULL) {
                new_next->next->prev = new_next;
            }
            block->next = new_next;
        } else {
            // Merge next block entirely
            block->size += HEADER_SIZE + next->size;
            block->next = next->next;
            if (next->next != NULL) {
                next->next->prev = block;
            }
        }
        
        return p;
    }
    
    // Need to allocate new block and copy
    void *new_ptr = arena_alloc(n);
    if (new_ptr == NULL) {
        return NULL;
    }
    
    size_t copy_size = block->size < req_size ? block->size : req_size;
    memcpy(new_ptr, p, copy_size);
    arena_free(p);
    
    return new_ptr;
}