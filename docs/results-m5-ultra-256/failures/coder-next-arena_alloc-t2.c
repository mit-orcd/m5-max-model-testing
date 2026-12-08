#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdalign.h>

static void *arena_buffer = NULL;
static size_t arena_size = 0;
static char *arena_end = NULL;
static char *arena_free_list = NULL;

typedef struct block_header {
    size_t size;              // size of the block excluding header (0 for sentinel)
    int is_free;              // 1 if free, 0 if allocated
    struct block_header *next;
    struct block_header *prev;
} block_header_t;

#define BLOCK_HEADER_SIZE ((sizeof(block_header_t) + _Alignof(block_header_t) - 1) & ~(_Alignof(block_header_t) - 1))
#define ALIGN_UP(p, a) (((uintptr_t)(p) + (a) - 1) & ~((a) - 1))

void arena_init(void *buf, size_t size) {
    if (!buf || size < BLOCK_HEADER_SIZE + sizeof(block_header_t)) {
        arena_buffer = NULL;
        arena_size = 0;
        arena_end = NULL;
        arena_free_list = NULL;
        return;
    }
    
    arena_buffer = buf;
    arena_size = size;
    arena_end = (char *)buf + size;
    
    // Initialize first block as free sentinel
    block_header_t *first = (block_header_t *)buf;
    first->size = size - BLOCK_HEADER_SIZE;
    first->is_free = 1;
    first->next = NULL;
    first->prev = NULL;
    
    arena_free_list = (char *)first;
}

static void remove_from_free_list(block_header_t *block) {
    if (!block || !block->is_free) return;
    
    char *block_ptr = (char *)block;
    if (arena_free_list == block_ptr) {
        arena_free_list = block->next ? block_ptr + BLOCK_HEADER_SIZE + block->size : NULL;
        return;
    }
    
    char *prev_free_ptr = arena_free_list;
    while (prev_free_ptr) {
        block_header_t *prev_free = (block_header_t *)prev_free_ptr;
        if ((char *)(prev_free->next) == block_ptr) {
            prev_free->next = block->next;
            if (block->next) {
                block_header_t *next_block = (block_header_t *)block->next;
                next_block->prev = prev_free;
            }
            return;
        }
        prev_free_ptr = prev_free->next;
    }
}

static void add_to_free_list(block_header_t *block) {
    if (!block || block->is_free) return;
    
    block->is_free = 1;
    
    // Merge with next block if it's free
    if (block->next) {
        block_header_t *next = (block_header_t *)block->next;
        if (next->is_free) {
            block->size += BLOCK_HEADER_SIZE + next->size;
            block->next = next->next;
            if (next->next) {
                block_header_t *next_next = (block_header_t *)next->next;
                next_next->prev = block;
            }
        }
    }
    
    // Merge with prev block if it's free
    if (block->prev) {
        block_header_t *prev = (block_header_t *)block->prev;
        if (prev->is_free) {
            prev->size += BLOCK_HEADER_SIZE + block->size;
            prev->next = block->next;
            if (block->next) {
                block_header_t *next = (block_header_t *)block->next;
                next->prev = prev;
            }
            block = prev;
        }
    }
    
    // Insert into free list
    block_header_t *current = (block_header_t *)arena_free_list;
    block_header_t *prev_free = NULL;
    
    while (current) {
        if ((char *)current > (char *)block) break;
        prev_free = current;
        current = current->next;
    }
    
    block->prev = prev_free;
    block->next = current;
    
    if (prev_free) {
        prev_free->next = block;
        if (current) {
            current->prev = block;
        }
    } else {
        arena_free_list = (char *)block;
        if (current) {
            current->prev = block;
        }
    }
}

void *arena_alloc(size_t n) {
    if (!arena_buffer) return NULL;
    if (n == 0) return NULL;
    
    // Align request
    n = ALIGN_UP(n, _Alignof(max_align_t));
    size_t required = BLOCK_HEADER_SIZE + n;
    
    block_header_t *current = (block_header_t *)arena_free_list;
    while (current) {
        if (current->size >= required) {
            // Found suitable block
            remove_from_free_list(current);
            
            // Split the block if there's enough space left
            size_t remaining = current->size - required;
            if (remaining >= BLOCK_HEADER_SIZE + sizeof(void*)) {
                block_header_t *new_block = (block_header_t *)((char *)current + BLOCK_HEADER_SIZE + n);
                new_block->size = remaining - BLOCK_HEADER_SIZE;
                new_block->is_free = 1;
                new_block->next = current->next;
                new_block->prev = current->prev;
                
                if (current->next) {
                    current->next->prev = new_block;
                }
                current->next = new_block;
                
                current->size = n;
            }
            
            current->is_free = 0;
            return (void *)((char *)current + BLOCK_HEADER_SIZE);
        }
        current = current->next;
    }
    
    return NULL;
}

void arena_free(void *p) {
    if (!p || !arena_buffer) return;
    
    block_header_t *block = (block_header_t *)((char *)p - BLOCK_HEADER_SIZE);
    
    // Verify it's within the arena bounds
    if ((char *)block < (char *)arena_buffer || 
        (char *)block + BLOCK_HEADER_SIZE > arena_end) {
        return;
    }
    
    add_to_free_list(block);
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (!arena_buffer) return NULL;
    
    block_header_t *block = (block_header_t *)((char *)p - BLOCK_HEADER_SIZE);
    
    // Verify it's within the arena bounds
    if ((char *)block < (char *)arena_buffer || 
        (char *)block + BLOCK_HEADER_SIZE > arena_end ||
        block->is_free) {
        return NULL;
    }
    
    // Align request
    size_t old_size = block->size;
    size_t new_size = ALIGN_UP(n, _Alignof(max_align_t));
    
    if (new_size <= old_size) {
        // Shrink if needed, but don't split - just leave extra space
        if (new_size == 0) {
            arena_free(p);
            return NULL;
        }
        // Split if there's enough leftover
        size_t remaining = old_size - new_size;
        if (remaining >= BLOCK_HEADER_SIZE + sizeof(void*)) {
            block_header_t *new_block = (block_header_t *)((char *)block + BLOCK_HEADER_SIZE + new_size);
            new_block->size = remaining - BLOCK_HEADER_SIZE;
            new_block->is_free = 1;
            new_block->next = block->next;
            new_block->prev = block->prev;
            
            if (block->next) {
                block->next->prev = new_block;
            }
            block->next = new_block;
            block->size = new_size;
            
            add_to_free_list(new_block);
        }
        return p;
    }
    
    // Try to grow in place
    size_t needed = new_size - old_size;
    block_header_t *next = block->next;
    
    if (next && (char *)next == (char *)block + BLOCK_HEADER_SIZE + old_size && 
        next->is_free && next->size >= needed) {
        // Grow into next block
        remove_from_free_list(next);
        
        size_t extra = next->size - needed;
        if (extra >= BLOCK_HEADER_SIZE + sizeof(void*)) {
            block_header_t *new_next = (block_header_t *)((char *)next + BLOCK_HEADER_SIZE + needed);
            new_next->size = extra - BLOCK_HEADER_SIZE;
            new_next->is_free = 1;
            new_next->next = next->next;
            new_next->prev = block;
            
            if (next->next) {
                next->next->prev = new_next;
            }
            block->next = new_next;
        } else {
            // Use entire next block
            block->size += next->size + BLOCK_HEADER_SIZE;
            block->next = next->next;
            if (next->next) {
                next->next->prev = block;
            }
        }
        return p;
    }
    
    // Need to allocate new block and copy
    void *new_ptr = arena_alloc(n);
    if (!new_ptr) {
        return NULL;
    }
    
    memcpy(new_ptr, p, old_size < n ? old_size : n);
    arena_free(p);
    return new_ptr;
}