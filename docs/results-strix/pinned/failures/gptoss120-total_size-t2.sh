total_size() {
    local dir=$1
    find "$dir" -type f -exec stat -f '%z' {} + 2>/dev/null |
        awk 'BEGIN{sum=0} {sum+=$1} END{print sum}'
}