top_freq() {
    local file="$1"
    if [[ -z "$file" ]]; then
        echo "Error: No file specified" >&2
        return 1
    fi
    sort "$file" | uniq -c | sort -rn | head -n 10 | sed 's/^[[:space:]]*\([0-9]*\)[[:space:]]*/\1 /'
}