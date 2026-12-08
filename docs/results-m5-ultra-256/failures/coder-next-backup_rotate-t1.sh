backup_rotate() {
    local dir="$1"
    local keep="$2"
    local files=()
    
    # Check if directory exists
    if [[ ! -d "$dir" ]]; then
        return 1
    fi
    
    # Get list of backup-*.tar.gz files sorted lexicographically descending (newest first)
    while IFS= read -r -d '' file; do
        files+=("$file")
    done < <(find "$dir" -maxdepth 1 -name 'backup-*.tar.gz' -type f -print0 | sort -z -r)
    
    # If we have more than keep files, delete the oldest ones
    if (( ${#files[@]} > keep )); then
        # Get files to delete (oldest first, so reverse the list after keeping the newest)
        local to_delete=("${files[@]:keep}")
        
        # Print and delete from oldest to newest (which is the order in to_delete)
        for file in "${to_delete[@]}"; do
            basename "$file"
            rm -f "$file"
        done
    fi
}