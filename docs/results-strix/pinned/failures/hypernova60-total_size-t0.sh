total_size() {
    local dir=$1
    total=$(find -- "$dir" -type f -print0 2>/dev/null |
        while IFS= read -r -d '' file; do
            stat -f %z "$file"
        done |
        awk 'BEGIN{s=0}{s+=$1} END{print s}')
    printf '%s\n' "$total"
}