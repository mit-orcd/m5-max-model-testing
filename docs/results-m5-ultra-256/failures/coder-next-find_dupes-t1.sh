find_dupes() {
    local dir="$1"
    if [[ ! -d "$dir" ]]; then
        echo "Error: '$dir' is not a directory" >&2
        return 1
    fi
    local tmp_file
    tmp_file=$(mktemp)
    trap 'rm -f "$tmp_file"' EXIT
    
    # Compute MD5 hashes for all regular files
    find "$dir" -type f -print0 | while IFS= read -r -d '' file; do
        hash=$(md5 -q "$file")
        printf '%s\t%s\n' "$hash" "$file"
    done | sort > "$tmp_file"
    
    # Group files by hash and output duplicates
    awk -F'\t' '
    {
        hash = $1
        path = $2
        if (hash in files) {
            files[hash] = files[hash] "\t" path
            count[hash]++
        } else {
            files[hash] = path
            count[hash] = 1
        }
    }
    END {
        # Get hashes with duplicates
        n = 0
        for (h in count) {
            if (count[h] > 1) {
                dup_hashes[++n] = h
            }
        }
        
        # Sort hashes by their first file path
        for (i = 1; i <= n; i++) {
            for (j = i + 1; j <= n; j++) {
                split(files[dup_hashes[i]], parts_i, "\t")
                split(files[dup_hashes[j]], parts_j, "\t")
                if (parts_i[1] > parts_j[1]) {
                    tmp = dup_hashes[i]
                    dup_hashes[i] = dup_hashes[j]
                    dup_hashes[j] = tmp
                }
            }
        }
        
        # Output groups
        for (i = 1; i <= n; i++) {
            h = dup_hashes[i]
            split(files[h], paths, "\t")
            
            # Sort paths within group
            m = asort(paths)
            
            # Print space-separated
            for (k = 1; k <= m; k++) {
                if (k > 1) printf " "
                printf "%s", paths[k]
            }
            printf "\n"
        }
    }
    ' "$tmp_file"
}