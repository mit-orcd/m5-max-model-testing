top_freq() {
    local file="$1"
    if [[ -z "$file" ]]; then
        echo "Usage: top_freq <file>" >&2
        return 1
    fi
    # Remove empty lines, sort, count, sort by count descending, keep top 10
    grep -v '^$' "$file" | sort | uniq -c |
        sort -k1,1nr |
        head -n 10 |
        awk '{print $1, $2}'
}