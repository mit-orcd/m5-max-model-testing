#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

#define BLOCK_MAGIC 0xDEADBEEF

typedef struct block_header {
    size_t size;           // size of the data area (excluding header)
    int is_free;           // 1 if free, 0 if allocated
    struct block_header *prev_free; // pointer to previous free block (circular for free list)
    struct block_header *next_free; // pointer to next free block
} block_header_t;

static void *arena_buffer = NULL;
static size_t arena_size = 0;
static block_header_t *free_list_head = NULL;

static size_t align_up(size_t n, size_t align) {
    return (n + align - 1) & ~(align - 1);
}

void arena_init(void *buf, size_t size) {
    if (!buf || size < sizeof(block_header_t) + _Alignof(block_header_t)) {
        arena_buffer = NULL;
        arena_size = 0;
        free_list_head = NULL;
        return;
    }
    
    arena_buffer = buf;
    arena_size = size;
    
    // Create initial free block covering the entire buffer
    block_header_t *initial_block = (block_header_t *)buf;
    initial_block->size = size - sizeof(block_header_t);
    initial_block->is_free = 1;
    initial_block->prev_free = initial_block;
    initial_block->next_free = initial_block;
    free_list_head = initial_block;
}

void *arena_alloc(size_t n) {
    if (!arena_buffer || n == 0) {
        return NULL;
    }
    
    // Align requested size
    size_t aligned_n = align_up(n, _Alignof(max_align_t));
    if (aligned_n < n) { // overflow check
        return NULL;
    }
    
    // Find first free block that fits
    block_header_t *block = free_list_head;
    if (!block) return NULL;
    
    block_header_t *start = block;
    do {
        if (block->is_free && block->size >= aligned_n) {
            // Found a suitable block
            size_t remaining = block->size - aligned_n;
            
            // Split the block if there's enough space for a new header + minimal data
            if (remaining >= sizeof(block_header_t) + _Alignof(block_header_t)) {
                block_header_t *new_block = (block_header_t *)((char *)block + sizeof(block_header_t) + aligned_n);
                new_block->size = remaining - sizeof(block_header_t);
                new_block->is_free = 1;
                
                // Update free list pointers
                new_block->prev_free = block->prev_free;
                new_block->next_free = block->next_free;
                block->prev_free->next_free = new_block;
                block->next_free->prev_free = new_block;
                
                block->size = aligned_n;
            }
            
            // Remove from free list
            block->prev_free->next_free = block->next_free;
            block->next_free->prev_free = block->prev_free;
            block->is_free = 0;
            
            // Update free list head if needed
            if (free_list_head == block) {
                free_list_head = block->next_free != block ? block->next_free : NULL;
            }
            
            return (void *)(block + 1);
        }
        block = block->next_free;
    } while (block != start);
    
    return NULL;
}

void arena_free(void *p) {
    if (!p || !arena_buffer) {
        return;
    }
    
    block_header_t *block = (block_header_t *)p - 1;
    
    // Already free? (defensive check)
    if (block->is_free) {
        return;
    }
    
    // Mark as free
    block->is_free = 1;
    
    // Insert into free list
    if (!free_list_head) {
        free_list_head = block;
        block->prev_free = block;
        block->next_free = block;
    } else {
        block->prev_free = free_list_head->prev_free;
        block->next_free = free_list_head;
        free_list_head->prev_free->next_free = block;
        free_list_head->prev_free = block;
    }
    
    // Merge with next block if free
    if (block->next_free != block && block->next_free->is_free) {
        block_header_t *next = block->next_free;
        
        // Remove next from free list
        block->next_free = next->next_free;
        next->next_free->prev_free = block;
        
        // Merge sizes
        block->size += sizeof(block_header_t) + next->size;
    }
    
    // Merge with previous block if free
    if (block->prev_free != block && block->prev_free->is_free) {
        block_header_t *prev = block->prev_free;
        
        // Remove current block from free list
        prev->next_free = block->next_free;
        block->next_free->prev_free = prev;
        
        // Merge sizes
        prev->size += sizeof(block_header_t) + block->size;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!arena_buffer) {
        return NULL;
    }
    
    if (!p) {
        return arena_alloc(n);
    }
    
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    
    block_header_t *block = (block_header_t *)p - 1;
    size_t old_size = block->size;
    
    // Align new size
    size_t aligned_n = align_up(n, _Alignof(max_align_t));
    if (aligned_n < n) {
        return NULL;
    }
    
    // If same or smaller (within alignment), just return
    if (aligned_n <= old_size) {
        return p;
    }
    
    // Check if next block is free and large enough to merge
    block_header_t *next = block->next_free;
    if (next != block && next->is_free && (old_size + sizeof(block_header_t) + next->size) >= aligned_n) {
        // Merge with next block
        size_t needed = aligned_n - old_size;
        
        // Remove next from free list
        block->next_free = next->next_free;
        next->next_free->prev_free = block;
        
        // Update size
        block->size = aligned_n;
        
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