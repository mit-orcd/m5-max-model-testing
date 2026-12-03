#include <stddef.h>
#include <stdalign.h>
#include <string.h>

#define ALIGNMENT _Alignof(max_align_t)
#define HEADER_SIZE ((sizeof(size_t) + ALIGNMENT - 1) / ALIGNMENT * ALIGNMENT)

typedef struct block_header {
    size_t size;
    int is_free;
    struct block_header *next;
} block_header_t;

static block_header_t *first_block;
static size_t total_size;
static size_t current_offset;

void arena_init(void *buf, size_t size) {
    if (size < HEADER_SIZE + sizeof(block_header_t)) {
        first_block = NULL;
        total_size = 0;
        return;
    }
    // Align the buffer start for the first block header
    char *aligned_buf = (char *)buf;
    size_t padding = (HEADER_SIZE - ((size_t)aligned_buf % HEADER_SIZE)) % HEADER_SIZE;
    if (padding == 0) padding = 0; // Already aligned if size is multiple, but we need to ensure header alignment
    
    // Actually, the buffer passed in is the raw memory. We need to place the header at an aligned address.
    // Let's assume the buffer is large enough. We will align the start of the first block header.
    // However, the problem says "All bookkeeping must live inside that buffer".
    // We can align the first block header within the buffer.
    
    char *base = (char *)buf;
    size_t aligned_start = (size_t)base + ((HEADER_SIZE - ((size_t)base % HEADER_SIZE)) % HEADER_SIZE);
    
    if (aligned_start + HEADER_SIZE > (size_t)base + size) {
        first_block = NULL;
        total_size = 0;
        return;
    }

    block_header_t *header = (block_header_t *)aligned_start;
    header->size = size - (aligned_start - (size_t)base) - HEADER_SIZE;
    header->is_free = 1;
    header->next = NULL;
    
    first_block = header;
    total_size = size;
    current_offset = aligned_start - (size_t)base;
}

static block_header_t *find_block_by_ptr(void *p) {
    block_header_t *curr = first_block;
    while (curr) {
        char *start = (char *)curr + HEADER_SIZE;
        if ((void *)start == p) {
            return curr;
        }
        curr = curr->next;
    }
    return NULL;
}

static block_header_t *find_free_block(size_t size) {
    block_header_t *curr = first_block;
    while (curr) {
        if (curr->is_free && curr->size >= size) {
            return curr;
        }
        curr = curr->next;
    }
    return NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    
    size_t aligned_n = (n + ALIGNMENT - 1) & ~(ALIGNMENT - 1);
    size_t total_needed = HEADER_SIZE + aligned_n;
    
    block_header_t *block = find_free_block(total_needed);
    if (!block) return NULL;
    
    // Split block if it's significantly larger than needed
    size_t remaining = block->size - total_needed;
    if (remaining > HEADER_SIZE + ALIGNMENT) {
        block_header_t *new_block = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
        new_block->size = remaining - HEADER_SIZE;
        new_block->is_free = 1;
        new_block->next = block->next;
        block->next = new_block;
        block->size = total_needed;
    }
    
    block->is_free = 0;
    return (char *)block + HEADER_SIZE;
}

void arena_free(void *p) {
    if (p == NULL) return;
    
    block_header_t *block = find_block_by_ptr(p);
    if (!block) return;
    
    block->is_free = 1;
    
    // Merge with next if free
    if (block->next && block->next->is_free) {
        block->size += HEADER_SIZE + block->next->size;
        block->next = block->next->next;
    }
    
    // Merge with previous if free
    block_header_t *prev = first_block;
    while (prev && prev != block && prev->next != block) {
        prev = prev->next;
    }
    
    if (prev && prev != block && prev->is_free) {
        prev->size += HEADER_SIZE + block->size;
        prev->next = block->next;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (p == NULL) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    
    block_header_t *block = find_block_by_ptr(p);
    if (!block) return NULL;
    
    size_t aligned_n = (n + ALIGNMENT - 1) & ~(ALIGNMENT - 1);
    size_t total_needed = HEADER_SIZE + aligned_n;
    
    // Check if we can grow into the next block
    if (block->next && block->next->is_free) {
        size_t next_size = block->next->size;
        size_t combined = block->size + HEADER_SIZE + next_size;
        
        if (combined >= total_needed) {
            // Check if we can merge the next block entirely
            if (combined - total_needed > HEADER_SIZE + ALIGNMENT) {
                // Split the merged block
                block->size = total_needed;
                block_header_t *new_block = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
                new_block->size = combined - total_needed - HEADER_SIZE;
                new_block->is_free = 1;
                new_block->next = block->next->next;
                block->next = new_block;
            } else {
                // Take the whole next block
                block->size = combined;
                block->next = block->next->next;
            }
            return p;
        }
    }
    
    // Cannot grow in place, need to allocate new
    void *new_p = arena_alloc(n);
    if (new_p == NULL) return NULL;
    
    size_t old_size = block->size;
    size_t copy_size = (n < old_size) ? n : old_size;
    memcpy(new_p, p, copy_size);
    
    arena_free(p);
    return new_p;
}