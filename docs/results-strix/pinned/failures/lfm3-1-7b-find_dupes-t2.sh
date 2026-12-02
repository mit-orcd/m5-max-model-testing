find_dupes() {
    local dir="$1"
    # Temporary file for MD5 hashes and paths
    mkdir -p /tmp/dupe_hashes
    # Process each regular file under dir recursively
    while IFS= read -r -d '' file; do
        # Compute MD5 using bsd md5 -r (no newline)
        local hash=$(md5sum -- "$file" | awk '{print $1}')
        # Store path and hash in a temp file entry: "hash\tpath\n"
        echo "${hash}\t${file}" >> "/tmp/dupe_hashes/${file%./*}_hashes.txt"
    done < <(find "$dir" -type f -print0)
    
    # Group files by hash
    local tmp_group_file="/tmp/dupe_groups_$$"
    > "$tmp_group_file"
    
    while IFS=$'\t' read -r hash path; do
        # Append to current group if same hash, else start new group
        if grep -q "^${hash}$" "$tmp_group_file"; then
            echo "${path}" >> "$tmp_group_file"
        else
            # New group: write header and add this file
            echo "${hash}\t${path}" >> "$tmp_group_file"
            # Start a new line for the group entries (we'll handle later)
            : # placeholder, we will rewrite after reading all lines? Simpler: use awk.
        fi
    done < "/tmp/dupe_hashes/${file%./*}_hashes.txt"  # This loop is messy; better approach:
}