total_size() {
    local dir="$1"
    local total=0
    local size
    while IFS= read -r -d '' f; do
        size=$(stat -f '%z' -- "$f" 2>/dev/null) || continue
        total=$((total + size))
    done < <(find "$dir" -type f -print0 2>/dev/null)
    printf '%d\n' "$total"
}