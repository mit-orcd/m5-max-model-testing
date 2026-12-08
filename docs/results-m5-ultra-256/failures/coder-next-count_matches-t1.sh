count_matches() {
    local pattern="$1"
    local file="$2"
    if [[ ! -f "$file" ]]; then
        echo 0
        return 1
    fi
    grep -Fcx "$pattern" "$file" 2>/dev/null | wc -l
}