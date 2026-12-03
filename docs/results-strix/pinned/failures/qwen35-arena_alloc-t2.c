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
    // Align the start of the buffer for the first block header
    char *aligned_buf = (char *)buf;
    size_t alignment_offset = (HEADER_SIZE - ((size_t)aligned_buf % ALIGNMENT)) % ALIGNMENT;
    if (alignment_offset == 0) alignment_offset = 0; // Already aligned if size is multiple, but we need to ensure header starts aligned
    
    // Actually, the buffer passed in is the raw memory. We need to place the first header
    // at an aligned address within that buffer.
    // Let's assume the buffer itself is aligned enough or we handle offset.
    // To be safe and simple: The first block header must be aligned.
    // We will calculate the offset to the first aligned address.
    
    size_t header_start = (HEADER_SIZE + ALIGNMENT - 1) / ALIGNMENT * ALIGNMENT;
    if (header_start > size) {
        first_block = NULL;
        total_size = 0;
        return;
    }
    
    block_header_t *header = (block_header_t *)((char *)buf + header_start);
    header->size = size - header_start - HEADER_SIZE;
    header->is_free = 1;
    header->next = NULL;
    
    first_block = header;
    total_size = size;
    current_offset = header_start + HEADER_SIZE + header->size;
}

static block_header_t *find_block(void *p) {
    block_header_t *curr = first_block;
    while (curr) {
        if ((void *)curr == p) return curr;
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
    
    size_t aligned_n = (n + ALIGNMENT - 1) / ALIGNMENT * ALIGNMENT;
    if (aligned_n < HEADER_SIZE) aligned_n = HEADER_SIZE; // Minimum block size
    
    block_header_t *block = find_free_block(aligned_n);
    if (!block) return NULL;
    
    // Split block if it's significantly larger than needed
    size_t remaining = block->size - aligned_n;
    if (remaining > HEADER_SIZE + ALIGNMENT) {
        block_header_t *new_block = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
        new_block->size = remaining - HEADER_SIZE;
        new_block->is_free = 1;
        new_block->next = block->next;
        block->next = new_block;
        block->size = aligned_n;
    }
    
    block->is_free = 0;
    return (void *)((char *)block + HEADER_SIZE);
}

void arena_free(void *p) {
    if (p == NULL) return;
    
    block_header_t *block = find_block(p);
    if (!block) return;
    
    block->is_free = 1;
    
    // Merge with next if free
    if (block->next && block->next->is_free) {
        block->size += HEADER_SIZE + block->next->size;
        block->next = block->next->next;
    }
    
    // Merge with previous if free
    block_header_t *prev = first_block;
    while (prev && prev->next != block) {
        prev = prev->next;
    }
    
    if (prev && prev->is_free) {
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
    
    block_header_t *block = find_block(p);
    if (!block) return NULL;
    
    size_t aligned_n = (n + ALIGNMENT - 1) / ALIGNMENT * ALIGNMENT;
    if (aligned_n < HEADER_SIZE) aligned_n = HEADER_SIZE;
    
    if (block->size >= aligned_n) {
        // Check if we can grow into the next block
        if (block->next && block->next->is_free) {
            size_t next_size = block->next->size;
            size_t needed = aligned_n - block->size;
            if (next_size >= needed) {
                // Grow into next block
                block->size += needed;
                // If there is still space left in the next block, we might need to split it
                // But the requirement says "grow into that neighbour". 
                // If we consume the whole next block, we merge. If we leave some, we split.
                // However, the simplest interpretation of "grow into" is to take the space.
                // Let's handle the split logic properly.
                
                size_t total_new_size = block->size + HEADER_SIZE + next_size;
                // We need to check if we can just extend the current block's size field
                // and remove the next block from the list if fully consumed, or split.
                
                // Actually, the logic is:
                // Current block size is S. We need N.
                // Next block is free with size M.
                // We need N - S more.
                // If M >= N - S, we can take it.
                
                // Let's recalculate:
                // Current block header is at 'block'.
                // Data starts at block + HEADER_SIZE.
                // Current data size is block->size.
                // We want new data size aligned_n.
                // Gap to fill = aligned_n - block->size.
                
                // If we take the next block, the new block header will be at 'block'.
                // The next block header will be removed or merged.
                
                // Let's do the merge logic:
                // We extend 'block' to include 'block->next'.
                // Then we check if we still need more space (unlikely if we checked M >= needed).
                // If we have extra space in the combined block, we split.
                
                size_t combined_size = block->size + HEADER_SIZE + next_size;
                block->size = combined_size;
                block->next = block->next->next;
                
                // Now check if we still need to split because combined_size > aligned_n
                // Wait, the logic above: if M >= needed, then combined_size >= aligned_n + HEADER_SIZE + (M - needed)
                // So we might have leftover space.
                
                // Let's restart the logic for realloc growth:
                // 1. Check if current block is large enough. If yes, done.
                // 2. If not, check next block.
                // 3. If next block is free and large enough to cover the deficit, merge.
                // 4. If merged block is still too big, split.
                
                // Re-evaluating step 3:
                // We need 'aligned_n'. Current is 'block->size'.
                // Deficit = aligned_n - block->size.
                // Next block size = next_size.
                // If next_size >= Deficit:
                //   We can merge.
                //   New size = block->size + HEADER_SIZE + next_size.
                //   But we only need 'aligned_n'.
                //   So we set block->size = aligned_n.
                //   The remainder (New size - aligned_n) becomes a new free block.
                
                // Wait, the requirement says "grow into that neighbour".
                // It implies we take the neighbour.
                // If we take the neighbour, we must ensure the new block is valid.
                
                // Correct logic:
                // 1. Calculate deficit = aligned_n - block->size.
                // 2. If deficit <= 0, we are good (handled in step 1).
                // 3. If deficit > 0 and next block exists and is free:
                //    If next_size >= deficit:
                //       We merge.
                //       block->size += HEADER_SIZE + next_size;
                //       block->next = block->next->next;
                //       // Now we have a huge block. We need to split it to leave the exact size.
                //       // But wait, we only needed 'aligned_n'.
                //       // So we set block->size = aligned_n.
                //       // The rest becomes a new free block.
                //       size_t remaining = block->size - aligned_n;
                //       if (remaining > HEADER_SIZE + ALIGNMENT) {
                //           block_header_t *new_free = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
                //           new_free->size = remaining - HEADER_SIZE;
                //           new_free->is_free = 1;
                //           new_free->next = block->next;
                //           block->next = new_free;
                //           block->size = aligned_n;
                //       } else {
                //           block->size = aligned_n; // Just shrink the size, no split needed
                //       }
                //       // Preserve data
                //       // Data is already in place, just size changed.
                //       return p;
                //    Else:
                //       Cannot grow in place. Need to allocate new block and copy.
                //       void *new_p = arena_alloc(n);
                //       if (!new_p) return NULL;
                //       memcpy(new_p, p, block->size < n ? block->size : n);
                //       arena_free(p);
                //       return new_p;
                
                // Let's refine the "grow" logic to be precise.
                // We are inside the "if (block->size >= aligned_n)" block? No, that was step 1.
                // We are in the "else" of step 1.
                
                // So:
                // if (block->size >= aligned_n) {
                //    // Check if we can grow into next
                //    if (block->next && block->next->is_free) {
                //        size_t deficit = aligned_n - block->size;
                //        if (block->next->size >= deficit) {
                //            // Merge
                //            block->size += HEADER_SIZE + block->next->size;
                //            block->next = block->next->next;
                //            // Now we have a block of size 'block->size' which is >= aligned_n.
                //            // We need to split if it's larger than aligned_n.
                //            if (block->size > aligned_n) {
                //                size_t remaining = block->size - aligned_n;
                //                if (remaining > HEADER_SIZE + ALIGNMENT) {
                //                    block_header_t *new_free = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
                //                    new_free->size = remaining - HEADER_SIZE;
                //                    new_free->is_free = 1;
                //                    new_free->next = block->next;
                //                    block->next = new_free;
                //                    block->size = aligned_n;
                //                } else {
                //                    block->size = aligned_n;
                //                }
                //            }
                //            return p;
                //        }
                //    }
                // }
                
                // If we reach here, we need to allocate new.
                void *new_p = arena_alloc(n);
                if (!new_p) return NULL;
                memcpy(new_p, p, block->size < n ? block->size : n);
                arena_free(p);
                return new_p;
            }
        }
    }
    
    // If we are here, we either didn't enter the "grow" logic or it failed.
    // But wait, the code structure above is inside a function.
    // Let's rewrite the function cleanly.
    
    // Re-implementing the logic inside the function properly:
    
    // 1. Check if current block is large enough
    if (block->size >= aligned_n) {
        // Check if we can grow into the next block
        if (block->next && block->next->is_free) {
            size_t deficit = aligned_n - block->size;
            if (block->next->size >= deficit) {
                // Merge with next
                block->size += HEADER_SIZE + block->next->size;
                block->next = block->next->next;
                
                // If the merged block is larger than needed, split it
                if (block->size > aligned_n) {
                    size_t remaining = block->size - aligned_n;
                    if (remaining > HEADER_SIZE + ALIGNMENT) {
                        block_header_t *new_free = (block_header_t *)((char *)block + HEADER_SIZE + aligned_n);
                        new_free->size = remaining - HEADER_SIZE;
                        new_free->is_free = 1;
                        new_free->next = block->next;
                        block->next = new_free;
                        block->size = aligned_n;
                    } else {
                        block->size = aligned_n;
                    }
                }
                return p;
            }
        }
        // If we are here, we have enough space but couldn't grow into next (or didn't need to).
        // Just return p.
        return p;
    }
    
    // 2. Not enough space, need to allocate new
    void *new_p = arena_alloc(n);
    if (!new_p) return NULL;
    memcpy(new_p, p, block->size < n ? block->size : n);
    arena_free(p);
    return new_p;
}