total_size() {
    local dir="$1"
    if [ ! -d "$dir" ]; then
        echo 0
        return
    fi
    find "$dir" -type f -print0 2>/dev/null | \
    while IFS= read -r -d '' file; do
        stat -f %z "$file"
    done | awk '{s+=$1} END{print s}'
}