count_matches() {
    local pattern="$1"
    local file="$2"
    if [[ -z "$file" || ! -f "$file" ]]; then
        echo 0
        return
    fi
    grep -F "$pattern" "$file" 2>/dev/null | wc -l
}