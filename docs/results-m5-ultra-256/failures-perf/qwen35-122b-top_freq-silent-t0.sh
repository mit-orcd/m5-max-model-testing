top_freq() {
    local file="$1"
    sort "$file" | uniq -c | sort -rn | head -n 10 | sed 's/^[[:space:]]*//'
}