top_freq() {
    local file="$1"
    if [[ -z "$file" ]]; then
        return 1
    fi
    sort "$file" | uniq -c | sort -rn | head -n 10 | awk '{print $1, $2}'
}