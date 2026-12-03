total_size() {
    local dir="$1"
    local total=0
    local file
    
    if [[ ! -d "$dir" ]]; then
        echo 0
        return
    fi
    
    # Use find with -print0 and process with a while loop to handle all special filenames
    while IFS= read -r -d '' file; do
        # Skip if not a regular file (e.g., symlinks to directories)
        if [[ -f "$file" && ! -L "$file" ]]; then
            # Get file size using stat with BSD format
            local size
            size=$(stat -f %z -- "$file" 2>/dev/null) || continue
            total=$((total + size))
        fi
    done < <(find "$dir" -type f -print0 2>/dev/null)
    
    echo "$total"
}