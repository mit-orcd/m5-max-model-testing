total_size() {
    local dir="$1"
    local total=0
    local entry
    local size

    if [[ ! -d "$dir" ]]; then
        printf '0\n'
        return
    fi

    while IFS= read -r -d '' entry; do
        if [[ -f "$entry" ]]; then
            size=$(stat -f '%z' -- "$entry" 2>/dev/null || printf '0')
            total=$((total + size))
        elif [[ -d "$entry" ]]; then
            total=$((total + $(total_size "$entry")))
        fi
    done < <(find "$dir" -mindepth 1 -print0 2>/dev/null)

    printf '%d\n' "$total"
}