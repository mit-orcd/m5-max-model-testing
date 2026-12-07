total_size() {
    local dir=$1 sum=0
    while IFS= read -r -d '' file; do
        size=$(stat -f%z "$file")
        sum=$((sum + size))
    done < <(find "$dir" -type f -print0 2>/dev/null)
    printf '%d\n' "$sum"
}