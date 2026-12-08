find_dupes() {
    local dir="$1"
    local -A hash_to_files
    local file hash
    
    # Generate hash->file mapping
    while IFS= read -r -d '' file; do
        hash=$(md5 -q "$file" 2>/dev/null) || continue
        if [[ -z "${hash_to_files[$hash]}" ]]; then
            hash_to_files[$hash]="$file"
        else
            hash_to_files[$hash]="${hash_to_files[$hash]}"$'\n'"$file"
        fi
    done < <(find "$dir" -type f -print0 2>/dev/null)
    
    # Output groups with 2+ files, sorted
    for hash in "${!hash_to_files[@]}"; do
        # Split files into array
        mapfile -t files <<< "${hash_to_files[$hash]}"
        # Skip if less than 2 files
        (( ${#files[@]} < 2 )) && continue
        
        # Sort the files in this group
        IFS=$'\n' sorted_files=($(sort <<< "${files[*]}")); unset IFS
        
        # Print sorted space-separated paths
        printf '%s\n' "${sorted_files[*]}"
    done | sort
}