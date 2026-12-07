top_freq() {
    local file="${1:-}"
    if [[ -z "$file" || ! -e "$file" ]]; then
        echo "Usage: top_freq <file>" >&2
        return 2
    fi
    cat "$file" |
        sort |
        uniq -c |
        sort -nr |
        head -n 10
}