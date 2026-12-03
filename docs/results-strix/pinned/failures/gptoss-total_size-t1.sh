total_size() {
    local dir="$1"
    local sum=0
    while IFS= read -r -d '' file; do
        # stat -f%z prints the file size in bytes
        local sz
        sz=$(stat -f%z "$file" 2>/dev/null || echo 0)
        sum=$((sum + sz))
    done < <(find "$dir" -type f -print0)
    printf '%d\n' "$sum"
}