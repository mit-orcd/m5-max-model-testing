total_size() {
    local dir=$1
    if [ -z "$dir" ]; then
        echo "Usage: total_size <dir>" >&2
        return 1
    fi
    find "$dir" -type f -exec stat -f %z {} + 2>/dev/null |
        awk '{s+=$1} END{print s+0}'
}