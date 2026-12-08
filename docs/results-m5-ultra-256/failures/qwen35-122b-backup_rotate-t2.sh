backup_rotate() {
    local dir="$1"
    local keep="$2"
    local count

    # Validate inputs
    if [[ -z "$dir" || -z "$keep" ]]; then
        echo "Usage: backup_rotate <dir> <keep>" >&2
        return 1
    fi

    if [[ ! -d "$dir" ]]; then
        echo "Error: Directory '$dir' does not exist" >&2
        return 1
    fi

    if ! [[ "$keep" =~ ^[0-9]+$ ]]; then
        echo "Error: 'keep' must be a non-negative integer" >&2
        return 1
    fi

    # Change to the target directory to handle filenames without paths
    cd "$dir" || return 1

    # Get list of matching files sorted lexicographically (newest first)
    # Using null delimiter to handle spaces in filenames safely
    local files=()
    while IFS= read -r -d '' file; do
        files+=("$file")
    done < <(find . -maxdepth 1 -name 'backup-*.tar.gz' -type f -print0 | sort -z -r)

    count=${#files[@]}

    # If we have fewer or equal files than keep, do nothing
    if (( count <= keep )); then
        return 0
    fi

    # Calculate how many to delete
    local to_delete=$((count - keep))

    # Delete the oldest files (which are at the end of our sorted array)
    # We need to delete the last 'to_delete' items
    local start_index=$((count - to_delete))

    for (( i = start_index; i < count; i++ )); do
        local filename="${files[$i]}"
        # Remove leading ./ if present
        filename="${filename#./}"
        rm -- "$filename"
        echo "$filename"
    done
}